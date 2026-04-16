import os
import json
import pandas as pd
import logging
from utils import setup_logging, load_config

def generate_species_indexes():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "generate_indexes.log")
    setup_logging(log_file)
    
    species_map = {
        "ecoli": "Escherichia coli",
        "kpneumoniae": "Klebsiella pneumoniae",
        "paeruginosa": "Pseudomonas aeruginosa",
        "abaumannii": "Acinetobacter baumannii",
        "saureus": "Staphylococcus aureus"
    }
    
    bvbrc_metadata_path = os.path.join(config['processed_dir'], "indexes", "bvbrc_genome_metadata.json")
    if not os.path.exists(bvbrc_metadata_path):
        logging.error("BV-BRC metadata not found.")
        return
        
    with open(bvbrc_metadata_path, 'r') as f:
        bvbrc_metadata = json.load(f)
        
    for slug, name in species_map.items():
        logging.info(f"Generating index for {name} ({slug})...")
        species_dir = os.path.join(config['processed_dir'], "species", slug)
        
        # Collect info about downloaded files for this species
        downloaded_files = os.listdir(species_dir) if os.path.exists(species_dir) else []
        
        # Subset of metadata for this species
        species_metadata = bvbrc_metadata.get(name, [])
        
        index_rows = []
        for g in species_metadata:
            gid = g['genome_id']
            index_rows.append({
                "genome_id": gid,
                "genome_name": g.get('genome_name'),
                "status": g.get('genome_status'),
                "country": g.get('isolation_country'),
                "has_fasta": f"{gid}.fna" in downloaded_files,
                "has_features": f"{gid}.features.tab" in downloaded_files,
                "has_amr_json": f"{gid}.amr.json" in downloaded_files
            })
            
        index_df = pd.DataFrame(index_rows)
        index_path = os.path.join(config['processed_dir'], "species", slug, "genome_index.csv")
        index_df.to_csv(index_path, index=False)
        logging.info(f"Saved index to {index_path}")

if __name__ == "__main__":
    generate_species_indexes()
