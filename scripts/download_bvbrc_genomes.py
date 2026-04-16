import os
import json
import logging
import requests
from utils import setup_logging, load_config, download_file, append_to_manifest
import datetime

def download_bvbrc_genome_files(genome_id, species_dir):
    config = load_config()
    api_base = config['sources']['bvbrc']['base_url']
    
    # Files to download via API
    # 1. FASTA Sequence
    fasta_url = f"{api_base}genome_sequence/?eq(genome_id,{genome_id})&http_download=true"
    fasta_path = os.path.join(species_dir, f"{genome_id}.fna")
    
    # 2. Features Table
    features_url = f"{api_base}genome_feature/?eq(genome_id,{genome_id})&http_download=true"
    features_path = os.path.join(species_dir, f"{genome_id}.features.tab")
    
    tasks = [
        (fasta_url, fasta_path, {"Accept": "application/dna+fasta"}),
        (features_url, features_path, {"Accept": "text/csv"}) # CSV/TSV
    ]
    
    success_count = 0
    for url, local_path, headers in tasks:
        if os.path.exists(local_path) and os.path.getsize(local_path) > 0:
            logging.info(f"File {os.path.basename(local_path)} already exists and is non-zero. Skipping.")
            success_count += 1
            continue
            
        if os.path.exists(local_path):
            os.remove(local_path)
            
        # Custom download call with POST for sequence/feature
        download_headers = {
            "Content-Type": "application/rqlquery+x-www-form-urlencoded",
            "Accept": "application/dna+fasta" if local_path.endswith('.fna') else "text/csv"
        }
        rql = f"eq(genome_id,{genome_id})"
        
        try:
            logging.info(f"Downloading {url} to {local_path} via POST")
            response = requests.post(url.split('?')[0], headers=download_headers, data=rql, stream=True, timeout=60)
            response.raise_for_status()
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            if os.path.getsize(local_path) < 100: # Very small file is likely an error message or empty
                 logging.error(f"Downloaded file {local_path} is suspiciously small ({os.path.getsize(local_path)} bytes).")
                 continue

            success_count += 1
            manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
            append_to_manifest(manifest_path, {
                "source": "bvbrc",
                "genome_id": genome_id,
                "file_name": os.path.basename(local_path),
                "url": url,
                "local_path": local_path,
                "size": os.path.getsize(local_path),
                "timestamp": datetime.datetime.now().isoformat(),
                "status": "success"
            })
        except Exception as e:
            logging.error(f"Failed to download {url}: {e}")
            
    return success_count == len(tasks)

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "download_bvbrc_genomes.log")
    setup_logging(log_file)
    
    metadata_path = os.path.join(config['processed_dir'], "indexes", "bvbrc_genome_metadata.json")
    if not os.path.exists(metadata_path):
        logging.error("Metadata file not found. Run get_bvbrc_metadata.py first.")
        return
        
    with open(metadata_path, 'r') as f:
        metadata = json.load(f)
        
    species_map = {
        "Escherichia coli": "ecoli",
        "Klebsiella pneumoniae": "kpneumoniae",
        "Pseudomonas aeruginosa": "paeruginosa",
        "Acinetobacter baumannii": "abaumannii",
        "Staphylococcus aureus": "saureus"
    }
    
    for species_name, genomes in metadata.items():
        species_slug = species_map.get(species_name, "unknown")
        species_dir = os.path.join(config['processed_dir'], "species", species_slug)
        os.makedirs(species_dir, exist_ok=True)
        
        # Prioritize genomes with amr_phenotypes
        selected_genomes = [g for g in genomes if g.get('amr_phenotypes')]
        if not selected_genomes:
            # Fallback to any genomes if none have amr_phenotypes listed in metadata summary
            selected_genomes = genomes[:5]
        else:
            selected_genomes = selected_genomes[:5]
            
        logging.info(f"Downloading {len(selected_genomes)} genomes for {species_name}")
        
        for genome in selected_genomes:
            genome_id = genome['genome_id']
            logging.info(f"Downloading genome {genome_id} ({genome['genome_name']})")
            download_bvbrc_genome_files(genome_id, species_dir)
            
            # Save the specific AMR phenotype table if available
            # This is often a separate API call in BV-BRC
            # p3-get-genome-drugs equivalent
            ph_url = f"{config['sources']['bvbrc']['base_url']}genome_amr/?eq(genome_id,{genome_id})&limit(1000)"
            ph_path = os.path.join(species_dir, f"{genome_id}.amr.json")
            if not os.path.exists(ph_path):
                try:
                    resp = requests.get(ph_url, timeout=30)
                    resp.raise_for_status()
                    with open(ph_path, 'w') as f:
                        json.dump(resp.json(), f, indent=2)
                except Exception as e:
                    logging.error(f"Failed to download AMR phenotypes for {genome_id}: {e}")

if __name__ == "__main__":
    main()
