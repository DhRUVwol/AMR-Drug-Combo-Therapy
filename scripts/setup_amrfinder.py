import os
import logging
from utils import setup_logging, load_config, download_file, append_to_manifest, get_checksum
import datetime

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "setup_amrfinder.log")
    setup_logging(log_file)
    
    # AMRFinderPlus database files from NCBI FTP
    base_url = "https://ftp.ncbi.nlm.nih.gov/pathogen/Antimicrobial_resistance/AMRFinderPlus/database/latest/"
    
    # Commonly needed database files
    files = [
        "version.txt",
        "AMR.LIB",
        "ReferenceGeneCatalog.txt",
        "ReferenceGeneHierarchy.txt",
        "fam.tsv",
        "taxa.tsv",
        "AMRProt.fa",
        "AMR_CDS.fa"
    ]
    
    raw_amr_dir = os.path.join(config['raw_dir'], "amrfinderplus")
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    
    logging.info(f"Starting AMRFinderPlus database setup from {base_url}")
    
    for file_name in files:
        url = f"{base_url}{file_name}"
        local_path = os.path.join(raw_amr_dir, file_name)
        
        if os.path.exists(local_path):
            logging.info(f"File {file_name} already exists. Skipping.")
            continue
            
        success = download_file(url, local_path)
        if success:
            append_to_manifest(manifest_path, {
                "source": "amrfinderplus",
                "file_name": file_name,
                "url": url,
                "local_path": local_path,
                "size": os.path.getsize(local_path),
                "timestamp": datetime.datetime.now().isoformat(),
                "status": "success"
            })

if __name__ == "__main__":
    main()
