import os
import pandas as pd
import json
import logging
import yaml
import glob
import re

# Setup logging
def setup_log(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, "feature_engineering.log")),
            logging.StreamHandler()
        ]
    )

def run_feature_engineering(config):
    features_dir = config['paths']['features_dir']
    os.makedirs(features_dir, exist_ok=True)
    
    # 1. Strain Entity Inventory
    logging.info("Building strain entity inventory...")
    strain_master_path = os.path.join(config['paths']['interim_dir'], "strain_master_raw_enriched.csv")
    df_strains = pd.read_csv(strain_master_path)
    
    # Create internal strain_key
    df_strains['strain_key'] = df_strains['biosample'].fillna(df_strains['raw_strain'])
    df_strains = df_strains[df_strains['strain_key'] != ""].drop_duplicates('strain_key')
    df_strains.to_csv(os.path.join(features_dir, "strain_entity_inventory.csv"), index=False)
    
    # 2. AMR Gene Features (Presence/Absence)
    logging.info("Extracting AMR gene features...")
    gene_data = []
    # Search for BV-BRC feature tables in species folders
    species_dir = os.path.join(config['paths']['processed_dir'], "species")
    feature_files = glob.glob(f"{species_dir}/**/*.features.tab", recursive=True)
    
    for f_path in feature_files:
        try:
            # Auto-detect separator as .tab files sometimes are actually comma-separated
            df_feat = pd.read_csv(f_path, sep=None, engine='python')
            
            # Remove quotes from column names if present
            df_feat.columns = [c.strip('"').strip() for c in df_feat.columns]
            
            # Fuzzy match columns
            col_map = {c.lower().replace("_", "").replace(" ", ""): c for c in df_feat.columns}
            
            id_col = col_map.get('genomeid')
            gene_col = col_map.get('genesymbol') or col_map.get('gene')
            prod_col = col_map.get('product')
            pgfam_col = col_map.get('pgfams') or col_map.get('patriccrossgenusfamilies(pgfams)') or col_map.get('pgfamid')

            if not id_col or not prod_col:
                logging.warning(f"Required columns missing in {f_path}. Cols: {list(df_feat.columns)}")
                continue
                
            genome_id = str(df_feat[id_col].iloc[0]).strip('"')
            # Filter to genomic features with AMR keywords in 'product'
            amr_mask = df_feat[prod_col].str.contains('lactamase|efflux|resistance|acetyltransferase|phosphotransferase', case=False, na=False)
            amr_subset = df_feat[amr_mask]
            
            for _, r in amr_subset.iterrows():
                gname = r.get(gene_col) if gene_col else None
                pgfam = r.get(pgfam_col) if pgfam_col else None
                product = r.get(prod_col)
                
                feat_id = ""
                if pd.notna(gname) and str(gname).strip() and str(gname).strip() != "":
                    feat_id = f"gene_{str(gname).strip().lower()}"
                elif pd.notna(pgfam) and str(pgfam).strip() and str(pgfam).strip() != "":
                    feat_id = f"pgfam_{str(pgfam).strip()}"
                elif pd.notna(product):
                    slug = re.sub(r'[^a-z0-9]', '_', str(product).lower())[:30].strip('_')
                    feat_id = f"prod_{slug}"
                
                if feat_id:
                    gene_data.append({"strain_key": genome_id, "feature": feat_id, "value": 1})
        except Exception as e:
            logging.warning(f"Error parsing {f_path}: {e}")
            
    df_gene_long = pd.DataFrame(gene_data)
    if not df_gene_long.empty:
        df_gene_pivot = df_gene_long.pivot_table(index='strain_key', columns='feature', values='value', fill_value=0)
        df_gene_pivot.to_csv(os.path.join(features_dir, "strain_amr_gene_features.csv"))
    else:
        df_gene_pivot = pd.DataFrame()
        logging.warning("No AMR gene features extracted.")

    # 3. Monotherapy Phenotype Features
    logging.info("Extracting monotherapy phenotype features...")
    pheno_data = []
    amr_json_files = glob.glob(f"{species_dir}/**/*.amr.json", recursive=True)
    
    for f_path in amr_json_files:
        try:
            with open(f_path, 'r') as fj:
                data = json.load(fj)
                for entry in data:
                    gid = str(entry.get('genome_id'))
                    drug = str(entry.get('antibiotic')).lower()
                    pheno = str(entry.get('resistant_phenotype')).upper()
                    if gid and drug and pheno:
                        val = 1 if pheno == 'RESISTANT' else (0 if pheno == 'SUSCEPTIBLE' else 0.5)
                        pheno_data.append({"strain_key": gid, "feature": f"pheno_{drug}", "value": val})
        except:
            pass
            
    df_pheno_long = pd.DataFrame(pheno_data)
    if not df_pheno_long.empty:
        df_pheno_pivot = df_pheno_long.groupby(['strain_key', 'feature'])['value'].mean().unstack(fill_value=0)
        df_pheno_pivot.to_csv(os.path.join(features_dir, "strain_monotherapy_features.csv"))
    else:
        df_pheno_pivot = pd.DataFrame()
        logging.warning("No monotherapy features extracted.")

    # 4. Final Matrix Consolidation
    logging.info("Consolidating final strain feature matrix...")
    # Start with inventory keys
    final_matrix = pd.DataFrame({"strain_key": df_strains['strain_key'].unique()})
    
    # Merge Features
    if not df_gene_pivot.empty:
        final_matrix = final_matrix.merge(df_gene_pivot, on='strain_key', how='left')
    if not df_pheno_pivot.empty:
        final_matrix = final_matrix.merge(df_pheno_pivot, on='strain_key', how='left')
        
    final_matrix = final_matrix.fillna(0)
    final_matrix.to_csv(os.path.join(features_dir, "strain_feature_matrix.csv"), index=False)
    
    # 5. Feature Dictionary
    logging.info("Generating feature dictionary...")
    dict_entries = []
    for col in final_matrix.columns:
        if col == 'strain_key': continue
        family = "AMR_GENE" if col.startswith("gene_") else ("PHENOTYPE" if col.startswith("pheno_") else "OTHER")
        dict_entries.append({
            "feature_name": col,
            "family": family,
            "description": f"Presence or status of {col}",
            "type": "binary/numeric"
        })
    pd.DataFrame(dict_entries).to_csv(os.path.join(features_dir, "strain_feature_dictionary.csv"), index=False)
    
    logging.info(f"Feature engineering completed. Matrix shape: {final_matrix.shape}")

if __name__ == "__main__":
    with open("configs/project_config.yaml", "r") as f:
        config = yaml.safe_load(f)
    setup_log(config['paths']['logs_dir'])
    run_feature_engineering(config)
