import os
import json
import logging
import pandas as pd
import yaml
from pathlib import Path

# Setup logging
def setup_profiling_logging(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, "profiling.log")),
            logging.StreamHandler()
        ]
    )

def profile_tabular(file_path, sep=None):
    try:
        # Auto-detect separator if not provided
        if sep is None:
            if file_path.endswith('.tsv'):
                sep = '\t'
            elif file_path.endswith('.csv'):
                sep = ','
            else:
                sep = None # pandas will auto-detect
        
        try:
            df = pd.read_csv(file_path, sep=sep, nrows=1000, engine='python')
        except:
            # Retry with no quoting - common in large bio-data with messy strings
            df = pd.read_csv(file_path, sep=sep, nrows=1000, engine='python', quoting=3)
        
        if df.empty:
            return None
            
        columns = []
        for col in df.columns:
            missing_count = df[col].isna().sum()
            unique_count = df[col].nunique()
            sample_vals = df[col].dropna().unique()[:5].tolist()
            dtype = str(df[col].dtype)
            
            # Detect ID-like columns
            is_id = False
            col_lower = str(col).lower()
            if any(x in col_lower for x in ['id', 'cid', 'accession', 'name', 'code', 'smiles', 'seq']):
                is_id = True
                
            columns.append({
                "column_name": col,
                "dtype": dtype,
                "missing_pct": (missing_count / len(df)) * 100,
                "unique_count_top1k": unique_count,
                "is_id_candidate": is_id,
                "samples": sample_vals
            })
            
        return {
            "row_count_estimate": "N/A (Sampled)",
            "columns": columns,
            "file_name": os.path.basename(file_path)
        }
    except Exception as e:
        logging.error(f"Error profiling {file_path}: {e}")
        return None

def detect_entities(columns):
    entities = []
    id_candidates = []
    
    for col in columns:
        name = str(col['column_name']).lower()
        if 'genome' in name:
            entities.append('genome/strain')
            id_candidates.append(col['column_name'])
        if 'pubchem' in name or 'cid' in name or 'smiles' in name:
            entities.append('drug')
            id_candidates.append(col['column_name'])
        if 'synergy' in name or 'loewe' in name or 'bliss' in name:
            entities.append('phenotype/label')
        if 'taxon' in name or 'species' in name:
            entities.append('species')
    return list(set(entities)), list(set(id_candidates))

def run_profiling(config):
    manifest_path = config['audit']['manifest_csv']
    if not os.path.exists(manifest_path):
        logging.error(f"Manifest not found at {manifest_path}. Run audit first.")
        return

    df_manifest = pd.read_csv(manifest_path)
    # Filter to tabular files that are parseable
    tabular_files = df_manifest[
        (df_manifest['detected_type'] == 'tabular') & 
        (df_manifest['is_parseable'].astype(str).str.strip().str.lower() == 'true')
    ]
    logging.info(f"Found {len(tabular_files)} parseable tabular files to profile.")
    
    table_profiles = []
    column_profiles = []
    identifier_candidates = []
    schema_catalog = {}

    for idx, row in tabular_files.iterrows():
        logging.info(f"Profiling {row['rel_path']}...")
        profile = profile_tabular(row['abs_path'])
        if profile:
            source = row['source']
            entities, ids = detect_entities(profile['columns'])
            
            table_profiles.append({
                "source": source,
                "file_name": profile['file_name'],
                "rel_path": row['rel_path'],
                "entities_detected": ", ".join(entities),
                "col_count": len(profile['columns'])
            })
            
            for col in profile['columns']:
                col_entry = col.copy()
                col_entry['source'] = source
                col_entry['file_name'] = profile['file_name']
                column_profiles.append(col_entry)
                
                if col['is_id_candidate']:
                    identifier_candidates.append({
                        "source": source,
                        "file": profile['file_name'],
                        "id_column": col['column_name'],
                        "samples": str(col['samples'])
                    })
            
            if source not in schema_catalog:
                schema_catalog[source] = {}
            schema_catalog[source][profile['file_name']] = profile

    # Save results
    os.makedirs(os.path.dirname(config['audit']['manifest_csv']), exist_ok=True)
    pd.DataFrame(table_profiles).to_csv("data/processed/schemas/source_table_profiles.csv", index=False)
    pd.DataFrame(column_profiles).to_csv("data/processed/schemas/source_column_profiles.csv", index=False)
    pd.DataFrame(identifier_candidates).to_csv("data/processed/schemas/source_identifier_candidates.csv", index=False)
    
    # Save Catalog JSON
    catalog_path = "data/processed/schemas/source_schema_catalog.json"
    with open(catalog_path, 'w') as f:
        json.dump(schema_catalog, f, indent=2)
    logging.info(f"Saved schema catalog to {catalog_path}")

    # Generate source-specific profiles (Markdown)
    for source, files in schema_catalog.items():
        profile_path = f"data/processed/schemas/{source}_profile.md"
        with open(profile_path, 'w') as f:
            f.write(f"# Source Profile: {source.upper()}\n\n")
            f.write(f"This source contains {len(files)} profiled tables.\n\n")
            
            for fname, p in files.items():
                f.write(f"## Table: {fname}\n")
                f.write("| Column | Dtype | Missing % | ID Candidate? | Samples |\n")
                f.write("|---|---|---|---|---|\n")
                for col in p['columns']:
                    f.write(f"| {col['column_name']} | {col['dtype']} | {col['missing_pct']:.1f}% | {col['is_id_candidate']} | {str(col['samples'])} |\n")
                f.write("\n")

    logging.info("Profiling completed successfully.")

if __name__ == "__main__":
    with open("configs/project_config.yaml", "r") as f:
        config = yaml.safe_load(f)
    setup_profiling_logging(config['paths']['logs_dir'])
    run_profiling(config)
