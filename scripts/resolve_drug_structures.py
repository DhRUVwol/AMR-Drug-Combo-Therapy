import os
import pandas as pd
import requests
import time
import logging
import yaml
import json
import urllib.parse

# Setup logging
def setup_log(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(os.path.join(log_dir, "drug_resolution.log")),
            logging.StreamHandler()
        ]
    )

def resolve_pubchem(name):
    """Query PubChem PUG REST API for SMILES and CID."""
    encoded_name = urllib.parse.quote(name)
    # CID is usually included in the PropertyTable by default or can be inferred.
    # Note: CanonicalSMILES is requested, but sometimes ConnectivitySMILES is returned.
    base_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{encoded_name}/property/CanonicalSMILES/JSON"
    try:
        response = requests.get(base_url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            props = data['PropertyTable']['Properties'][0]
            smiles = props.get('CanonicalSMILES') or props.get('ConnectivitySMILES')
            cid = props.get('CID')
            return smiles, cid
        elif response.status_code == 404:
            logging.warning(f"Drug not found in PubChem: {name}")
        else:
            logging.error(f"PubChem API error {response.status_code} for {name}")
    except Exception as e:
        logging.error(f"Connection error for {name}: {e}")
    return None, None

def main():
    with open("configs/project_config.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    setup_log(config['paths']['logs_dir'])
    interim_dir = config['paths']['interim_dir']
    features_dir = config['paths']['features_dir']
    os.makedirs(features_dir, exist_ok=True)
    
    crosswalk_path = os.path.join(interim_dir, "drug_name_crosswalk.csv")
    if not os.path.exists(crosswalk_path):
        logging.error(f"Crosswalk not found: {crosswalk_path}")
        return
        
    df_drugs = pd.read_csv(crosswalk_path)
    
    # Check for existing mapping to avoid redundant API calls
    mapping_path = os.path.join(features_dir, "drug_structure_mapping.csv")
    if os.path.exists(mapping_path):
        df_existing = pd.read_csv(mapping_path)
        existing_map = dict(zip(df_existing['drug_key'], df_existing['smiles']))
        existing_cid = dict(zip(df_existing['drug_key'], df_existing.get('cid', [None]*len(df_existing))))
    else:
        existing_map = {}
        existing_cid = {}
        
    resolved_data = []
    
    # Priority drugs already known (optional override/seed)
    hardcoded_map = {
        "amoxicillin": "CC1([C@@H](N2[C@H](S1)[C@@H](C2=O)NC(=O)[C@@H](C3=CC=C(C=C3)O)N)C(=O)O)C",
        "ciprofloxacin": "C1CC1N2C=C(C(=O)C3=CC(F)=C(C=C23)N4CCNCC4)C(=O)O",
        "meropenem": "C[C@@H]1[C@H]2[C@@H](C(=O)N2C(=C1S[C@H]3C[C@@H](NC3)C(=O)N(C)C)C(=O)O)[C@@H](C)O",
        "gentamicin": "CN[C@@H]1[C@H](O)[C@@H](O[C@H]2[C@H](O)[C@@H](O[C@@H]3[C@@H](N)C[C@@H](N)[C@H](O3)[C@H](C)N)O[C@@H]2N)O[C@H]1C",
        "tetracycline": "CN(C)[C@H]1[C@@H]2C[C@@H]3C(=C(O)C(=O)C3=C(O)[C@]2(O)C(=O)C(=C1O)C(=O)N)C"
    }

    logging.info(f"Starting resolution for {len(df_drugs)} drugs...")
    
    for idx, row in df_drugs.iterrows():
        raw_name = row['raw_name']
        clean_name = str(row['clean_name']).lower()
        
        # Check cache/existing
        smiles = None
        cid = None
        
        if clean_name in hardcoded_map:
            smiles = hardcoded_map[clean_name]
            logging.info(f"Using hardcoded SMILES for {clean_name}")
        elif raw_name in existing_map and pd.notna(existing_map[raw_name]):
            smiles = existing_map[raw_name]
            cid = existing_cid.get(raw_name)
            logging.info(f"Using existing SMILES for {raw_name}")
        else:
            # Query PubChem
            logging.info(f"Querying PubChem for: {clean_name}")
            smiles, cid = resolve_pubchem(clean_name)
            time.sleep(0.5) # Rate limiting
            
        resolved_data.append({
            "drug_key": raw_name,
            "canonical_name": row['canonical_name'],
            "clean_name": clean_name,
            "smiles": smiles,
            "cid": cid,
            "confidence": 1.0 if smiles else 0.0,
            "source": "PubChem" if smiles and not clean_name in hardcoded_map else "Hardcoded/Lookup"
        })
        
    df_resolved = pd.DataFrame(resolved_data)
    df_resolved.to_csv(mapping_path, index=False)
    
    success_count = df_resolved['smiles'].notna().sum()
    logging.info(f"Resolution complete. Resolved {success_count}/{len(df_resolved)} drugs.")
    
    # Update crosswalk with CIDs
    df_drugs['cid'] = df_resolved['cid']
    df_drugs.to_csv(crosswalk_path, index=False)

if __name__ == "__main__":
    main()
