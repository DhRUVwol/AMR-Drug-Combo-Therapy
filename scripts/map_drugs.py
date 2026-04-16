import os
import logging
import requests
import json
import time
from utils import setup_logging, load_config, append_to_manifest

def get_pubchem_info(drug_name):
    # PUG REST API: https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/<name>/property/CanonicalSMILES,CID/JSON
    base_url = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name"
    url = f"{base_url}/{requests.utils.quote(drug_name)}/property/CanonicalSMILES,CID/JSON"
    
    try:
        response = requests.get(url, timeout=15)
        if response.status_code == 200:
            data = response.json()
            return data['PropertyTable']['Properties'][0]
        return None
    except Exception as e:
        logging.error(f"Error fetching PubChem info for {drug_name}: {e}")
        return None

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "map_drugs.log")
    setup_logging(log_file)
    
    # Sample drugs to test the mapping script
    test_drugs = ["Ciprofloxacin", "Amoxicillin", "Meropenem", "Gentamicin", "Tetracycline"]
    
    results = []
    logging.info("Starting PubChem drug mapping script...")
    
    for drug in test_drugs:
        logging.info(f"Mapping {drug}...")
        info = get_pubchem_info(drug)
        if info:
            info['drug_name'] = drug
            results.append(info)
        else:
            results.append({"drug_name": drug, "CID": None, "CanonicalSMILES": None, "status": "not_found"})
        time.sleep(0.5) # Politeness
        
    output_path = os.path.join(config['processed_dir'], "indexes", "drug_master_raw.json")
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
        
    logging.info(f"Drug mapping results saved to {output_path}")

if __name__ == "__main__":
    main()
