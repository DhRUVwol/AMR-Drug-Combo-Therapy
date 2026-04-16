import os
import logging
from utils import setup_logging, load_config, download_file, append_to_manifest
import datetime

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "download_drugcomb.log")
    setup_logging(log_file)
    
    # DrugComb curated datasets often hosted on Zenodo or directly
    # Using the primary summary table from DrugComb portal
    url = "https://drugcomb.fimm.fi/api/v1.0/summary_table" # This is for API
    # Bulk files are often at https://drugcomb.org/download/
    
    # I'll download a couple of core datasets known for AMR/Synergy
    # summary_v_1_5.csv is the latest stable
    bulk_url = "https://zenodo.org/records/15235991/files/summary_v_1_5.csv?download=1"
    
    raw_drugcomb_dir = os.path.join(config['raw_dir'], "drugcomb")
    local_path = os.path.join(raw_drugcomb_dir, "summary_v_1_5.csv")
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    
    logging.info(f"Downloading DrugComb curated data from Zenodo: {bulk_url}")
    success = download_file(bulk_url, local_path)
    
    if success:
        append_to_manifest(manifest_path, {
            "source": "drugcomb",
            "file_name": "summary_table_v1.4.csv",
            "url": bulk_url,
            "local_path": local_path,
            "size": os.path.getsize(local_path),
            "timestamp": datetime.datetime.now().isoformat(),
            "status": "success"
        })

if __name__ == "__main__":
    main()
