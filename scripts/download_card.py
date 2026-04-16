import os
import logging
from utils import setup_logging, load_config, download_file, append_to_manifest, get_checksum
import datetime

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "download_card.log")
    setup_logging(log_file)
    
    url = config['sources']['card']['download_url']
    raw_card_dir = os.path.join(config['raw_dir'], "card")
    local_path = os.path.join(raw_card_dir, "card_latest.tar.bz2")
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    
    logging.info(f"Downloading CARD data from {url}")
    success = download_file(url, local_path)
    
    if success:
        checksum = get_checksum(local_path)
        append_to_manifest(manifest_path, {
            "source": "card",
            "file_name": "card_latest.tar.bz2",
            "url": url,
            "local_path": local_path,
            "size": os.path.getsize(local_path),
            "checksum": checksum,
            "timestamp": datetime.datetime.now().isoformat(),
            "status": "success"
        })
        logging.info("CARD download complete.")
    else:
        logging.error("CARD download failed.")

if __name__ == "__main__":
    main()
