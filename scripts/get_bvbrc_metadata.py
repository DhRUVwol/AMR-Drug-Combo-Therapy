import requests
import json
import os
import logging
import time
from utils import setup_logging, load_config

import urllib.parse

def query_bvbrc_genomes(species_name, limit=100, retries=3, delay=5):
    config = load_config()
    base_url = f"{config['sources']['bvbrc']['base_url']}genome/"
    
    # Encode spaces and special chars
    encoded_species = urllib.parse.quote(f'"{species_name}"')
    query = f"eq(genome_name,{encoded_species})&limit({limit})&sort(+genome_name)&select(genome_id,genome_name,genome_status,isolation_country,host_name,collection_date,amr_phenotypes)"
    url = f"{base_url}?{query}"
    
    headers = {
        "Accept": "application/json"
    }
    
    for i in range(retries):
        try:
            logging.info(f"Querying BV-BRC for {species_name} (Attempt {i+1}/{retries})...")
            response = requests.get(url, headers=headers, timeout=60)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logging.error(f"Error querying BV-BRC for {species_name}: {e}")
            if i < retries - 1:
                time.sleep(delay)
    return []

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "bvbrc_metadata.log")
    setup_logging(log_file)
    
    species_list = config['sources']['bvbrc']['species']
    all_metadata = {}
    
    for species in species_list:
        genomes = query_bvbrc_genomes(species)
        all_metadata[species] = genomes
        logging.info(f"Retrieved {len(genomes)} genomes for {species}")
    
    metadata_path = os.path.join(config['processed_dir'], "indexes", "bvbrc_genome_metadata.json")
    with open(metadata_path, 'w') as f:
        json.dump(all_metadata, f, indent=2)
    
    logging.info(f"Saved BV-BRC genome metadata to {metadata_path}")

if __name__ == "__main__":
    main()
