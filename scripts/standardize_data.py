import os
import pandas as pd
import json
import logging
import datetime
import yaml
import re

# Setup logging
def setup_log(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, "standardization.log")),
            logging.StreamHandler()
        ]
    )

def normalize_name(name):
    if pd.isna(name):
        return ""
    # Lowercase, strip, remove extra spaces
    name = str(name).lower().strip()
    name = re.sub(r'\s+', ' ', name)
    # Remove some common salt/form suffixes if needed (simple heuristic for now)
    # name = name.replace(" hydrochloride", "").replace(" hcl", "") 
    return name

def run_standardization(config):
    interim_dir = config['paths']['interim_dir']
    os.makedirs(interim_dir, exist_ok=True)
    
    decision_log = []
    
    # 1. DRUG STANDARDIZATION
    logging.info("Starting drug standardization...")
    
    # Load ACDB Targets for drug names
    acdb_targets_path = os.path.join(config['paths']['raw_dir'], "acdb", "Targets.csv")
    df_acdb_drugs = pd.read_csv(acdb_targets_path, encoding='utf-8-sig') # Handle BOM
    
    # Robust column detection: First column is usually the drug Name in this file
    drug_col = None
    cols_lower = [str(c).lower() for c in df_acdb_drugs.columns]
    if 'name' in cols_lower:
        drug_col = df_acdb_drugs.columns[cols_lower.index('name')]
    elif 'target' in cols_lower:
        drug_col = df_acdb_drugs.columns[cols_lower.index('target')]
    else:
        drug_col = df_acdb_drugs.columns[0]
        
    raw_drug_names = df_acdb_drugs[drug_col].dropna().unique().tolist()
    logging.info(f"Using column '{drug_col}' for drug names in ACDB.")
    
    # 3. DrugComb Synergy Labels
    logging.info("Starting DrugComb combo standardization...")
    drugcomb_path = os.path.join(config['paths']['raw_dir'], "drugcomb", "summary_v_1_5.csv")
    if os.path.exists(drugcomb_path):
        # Read a subset to avoid memory blowup if file is huge
        df_dc_labels = pd.read_csv(drugcomb_path, usecols=['drug_row', 'drug_col', 'cell_line_name', 'synergy_zip', 'study_name'])
        
        # We need to map drug_row/col to our canonical_name
        # And cell_line_name to strain_key
        df_dc_labels.rename(columns={
            'drug_row': 'drug_a',
            'drug_col': 'drug_b',
            'cell_line_name': 'strain',
            'synergy_zip': 'standard_label',
            'study_name': 'source'
        }, inplace=True)
        
        # Save standardized labels
        df_dc_labels.to_csv(os.path.join(interim_dir, "acdb_combo_labels_standardized.csv"), index=False)
        logging.info(f"Standardized {len(df_dc_labels)} combo labels from DrugComb.")
    else:
        logging.warning("No DrugComb synergy file found.")
        
    unique_raw_drugs = sorted(list(set(raw_drug_names)))
    logging.info(f"Harvested {len(unique_raw_drugs)} unique raw drug names.")
    
    drug_crosswalk = []
    for raw in unique_raw_drugs:
        clean = normalize_name(raw)
        # Attempt canonical mapping (Placeholder for CID/SMILES lookup)
        # In a real scenario, we'd join with the PubChem master JSON here.
        drug_crosswalk.append({
            "raw_name": raw,
            "clean_name": clean,
            "canonical_name": clean.capitalize(), # Simple heuristic
            "cid": "PENDING", # Placeholder
            "mapping_confidence": 0.8 if clean == raw.lower() else 0.5,
            "source": "ACDB/DrugComb"
        })
    
    df_drug_crosswalk = pd.DataFrame(drug_crosswalk)
    df_drug_crosswalk.to_csv(os.path.join(interim_dir, "drug_name_crosswalk.csv"), index=False)
    
    # 2. SPECIES/STRAIN STANDARDIZATION
    logging.info("Starting species/strain standardization...")
    
    # Extract from NCBI and BV-BRC folders
    strain_inventory = []
    species_list = config['species'] # From project_config.yaml
    
    for spec in species_list:
        spec_slug = spec['slug']
        spec_name = spec['name']
        
        # Check NCBI Metadata
        ncbi_meta_path = os.path.join(config['paths']['raw_dir'], "ncbi_pathogen", spec_slug, "metadata.tsv")
        if os.path.exists(ncbi_meta_path):
            try:
                # Read without usecols to avoid mismatch errors
                df_ncbi = pd.read_csv(ncbi_meta_path, sep='\t', nrows=1000, quoting=3)
                
                # Identify available columns
                cols = df_ncbi.columns
                name_col = next((c for c in cols if 'scientific_name' in str(c).lower()), None)
                strain_col = next((c for c in cols if 'strain' in str(c).lower()), None)
                bio_col = next((c for c in cols if 'biosample' in str(c).lower()), None)
                
                for _, r in df_ncbi.iterrows():
                    strain_inventory.append({
                        "raw_strain": str(r.get(strain_col, '')) if strain_col else '',
                        "raw_species": str(r.get(name_col, '')) if name_col else '',
                        "clean_species": spec_name,
                        "biosample": r.get(bio_col, '') if bio_col else '',
                        "source": "NCBI"
                    })
            except Exception as e:
                logging.error(f"Error reading {ncbi_meta_path}: {e}")
                
    df_strain_raw = pd.DataFrame(strain_inventory).drop_duplicates()
    df_strain_raw.to_csv(os.path.join(interim_dir, "strain_master_raw_enriched.csv"), index=False)
    
    # 3. ACDB COMBO STANDARDIZATION
    # Note: ACDB Combo labels are usually in specific species files.
    # We harvest them and map them.
    logging.info("Starting ACDB combo standardization...")
    acdb_combos = []
    # Placeholder search for combo files
    for root, dirs, files in os.walk(os.path.join(config['paths']['raw_dir'], "acdb")):
        for f in files:
            if "descriptors" not in f.lower() and f.endswith(".csv") and f != "Targets.csv":
                try:
                    df_c = pd.read_csv(os.path.join(root, f), nrows=100) # Sample
                    # Basic mapping of columns - might need adjustment per file
                    acdb_combos.append({
                        "file": f,
                        "rows": len(df_c),
                        "columns": list(df_c.columns)
                    })
                except:
                    pass
    
    # Decision Log
    decision_log.append({
        "timestamp": datetime.datetime.now().isoformat(),
        "transformation": "Normalization",
        "scope": "Drug Names",
        "reasoning": "Standardize to lowercase and trim whitespace for primary key matching",
        "confidence": "High"
    })
    
    pd.DataFrame(decision_log).to_csv(os.path.join(interim_dir, "integration_decision_log.csv"), index=False)
    
    logging.info("Standardization phase completed.")

if __name__ == "__main__":
    with open("configs/project_config.yaml", "r") as f:
        config = yaml.safe_load(f)
    setup_log(config['paths']['logs_dir'])
    run_standardization(config)
