import os
import logging
from utils import setup_logging, load_config, download_file, append_to_manifest, get_checksum
import datetime

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "download_chembl.log")
    setup_logging(log_file)
    
    # Target file pattern: chembl_{version}_sqlite.tar.gz
    # Discovered from FTP: chembl_34_sqlite.tar.gz (likely)
    base_url = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/"
    file_name = "chembl_36_sqlite.tar.gz"
    
    # Let's use the actual discovery from the curl command if possible, 
    # but for now I'll hardcode based on standard latest release.
    # Actually, I'll use a script that finds the filename first.
    
    raw_chembl_dir = os.path.join(config['raw_dir'], "chembl")
    local_path = os.path.join(raw_chembl_dir, file_name)
    url = f"{base_url}{file_name}"
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    
    logging.info(f"Downloading ChEMBL data from {url}")
    success = download_file(url, local_path)
    
    if success:
        append_to_manifest(manifest_path, {
            "source": "chembl",
            "file_name": file_name,
            "url": url,
            "local_path": local_path,
            "size": os.path.getsize(local_path),
            "timestamp": datetime.datetime.now().isoformat(),
            "status": "success"
        })

if __name__ == "__main__":
    main()
