import os
import pandas as pd
import json
import logging
import yaml
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors

# Setup logging
def setup_log(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, "drug_features.log")),
            logging.StreamHandler()
        ]
    )

def calculate_fingerprint(smiles, radius=2, nBits=2048):
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius=radius, nBits=nBits)
            return list(fp.ToBitString())
        return None
    except:
        return None

def calculate_descriptors(smiles):
    try:
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            return {
                "mw": Descriptors.MolWt(mol),
                "logp": Descriptors.MolLogP(mol),
                "hbd": Descriptors.NumHDonors(mol),
                "hba": Descriptors.NumHAcceptors(mol),
                "tpsa": Descriptors.TPSA(mol),
                "rotatable_bonds": Descriptors.NumRotatableBonds(mol)
            }
        return None
    except:
        return None

def run_drug_feature_engineering(config):
    features_dir = config['paths']['features_dir']
    os.makedirs(features_dir, exist_ok=True)
    
    # 1. Load Drug Inventory
    logging.info("Loading drug inventory...")
    crosswalk_path = os.path.join(config['paths']['interim_dir'], "drug_name_crosswalk.csv")
    df_drugs = pd.read_csv(crosswalk_path)
    
    # 2. Resolve Structures (Loading from mapping file)
    logging.info("Loading molecular structures from mapping file...")
    mapping_path = os.path.join(features_dir, "drug_structure_mapping.csv")
    if not os.path.exists(mapping_path):
        logging.error(f"Structure mapping file not found: {mapping_path}")
        return
        
    df_struct = pd.read_csv(mapping_path)
    # Only keep those with SMILES
    df_struct = df_struct[df_struct['smiles'].notna()].copy()
    logging.info(f"Loaded {len(df_struct)} structures for processing.")
    
    # 3. Compute Features
    logging.info("Computing fingerprints and descriptors...")
    fp_features = []
    desc_features = []
    
    for idx, row in df_struct.iterrows():
        if row['smiles']:
            # Fingerprint
            fp = calculate_fingerprint(row['smiles'])
            if fp:
                fp_entry = {"drug_key": row['drug_key']}
                for i, b in enumerate(fp):
                    fp_entry[f"fp_{i}"] = int(b)
                fp_features.append(fp_entry)
            
            # Descriptors
            desc = calculate_descriptors(row['smiles'])
            if desc:
                desc['drug_key'] = row['drug_key']
                desc_features.append(desc)
                
    if fp_features:
        pd.DataFrame(fp_features).to_csv(os.path.join(features_dir, "drug_fingerprint_features.csv"), index=False)
    if desc_features:
        pd.DataFrame(desc_features).to_csv(os.path.join(features_dir, "drug_descriptor_features.csv"), index=False)
    
    # 4. Final Matrix Consolidation
    logging.info("Consolidating drug feature matrix...")
    df_fp = pd.DataFrame(fp_features)
    df_desc = pd.DataFrame(desc_features)
    
    if not df_fp.empty and not df_desc.empty:
        final_matrix = df_desc.merge(df_fp, on='drug_key', how='inner')
        final_matrix.to_csv(os.path.join(features_dir, "drug_feature_matrix.csv"), index=False)
        logging.info(f"Drug feature matrix created. Shape: {final_matrix.shape}")
    else:
        logging.warning("No features consolidated. Check SMILES resolution.")

if __name__ == "__main__":
    with open("configs/project_config.yaml", "r") as f:
        config = yaml.safe_load(f)
    setup_log(config['paths']['logs_dir'])
    run_drug_feature_engineering(config)
