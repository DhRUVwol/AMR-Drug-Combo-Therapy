import os
import logging
from utils import setup_logging, load_config, download_file, get_checksum, append_to_manifest
import datetime

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "download_acdb.log")
    setup_logging(log_file)
    
    source_config = config['sources']['acdb']
    base_url = source_config['base_url']
    raw_acdb_dir = os.path.join(config['raw_dir'], "acdb")
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    
    logging.info("Starting ACDB download process...")
    
    for file_name in source_config['files']:
        url = base_url + file_name
        local_path = os.path.join(raw_acdb_dir, file_name)
        
        if os.path.exists(local_path):
            logging.info(f"File {file_name} already exists. Skipping download.")
            continue
            
        success = download_file(url, local_path)
        
        if success:
            checksum = get_checksum(local_path)
            entry = {
                "source": "acdb",
                "file_name": file_name,
                "url": url,
                "local_path": local_path,
                "size": os.path.getsize(local_path),
                "checksum": checksum,
                "timestamp": datetime.datetime.now().isoformat(),
                "status": "success"
            }
        else:
            entry = {
                "source": "acdb",
                "file_name": file_name,
                "url": url,
                "local_path": local_path,
                "size": 0,
                "checksum": "",
                "timestamp": datetime.datetime.now().isoformat(),
                "status": "failed",
                "notes": "Failed after multiple retries"
            }
        
        append_to_manifest(manifest_path, entry)

if __name__ == "__main__":
    main()
