import os
import logging
from utils import setup_logging, load_config, download_file, append_to_manifest
import datetime

def main():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "download_ncbi.log")
    setup_logging(log_file)
    
    base_url = config['sources']['ncbi_pathogen']['base_url']
    
    # Discovered paths from browser/research
    species_configs = {
        "ecoli": {
            "dir": "Escherichia_coli_Shigella",
            "metadata": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Escherichia_coli_Shigella/latest_snps/Metadata/PDG000000004.5983.metadata.tsv",
            "ast": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Escherichia_coli_Shigella/latest_snps/AMR/PDG000000004.5983.amr.metadata.tsv"
        },
        "kpneumoniae": {
            "dir": "Klebsiella",
            "metadata": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Klebsiella/latest_snps/Metadata/PDG000000012.2372.metadata.tsv",
            "ast": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Klebsiella/latest_snps/AMR/PDG000000012.2372.amr.metadata.tsv"
        },
        "paeruginosa": {
            "dir": "Pseudomonas_aeruginosa",
            "metadata": f"{base_url}Pseudomonas_aeruginosa/latest/latest.metadata.tsv",
            "ast": f"{base_url}Pseudomonas_aeruginosa/latest/latest.AST.tsv"
        },
        "abaumannii": {
            "dir": "Acinetobacter",
            "metadata": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Acinetobacter/latest_snps/Metadata/PDG000000010.1805.metadata.tsv",
            "ast": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Acinetobacter/latest_snps/AMR/PDG000000010.1805.amr.metadata.tsv"
        },
        "saureus": {
            "dir": "Staphylococcus_aureus",
            "metadata": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Staphylococcus_aureus/latest_snps/Metadata/PDG000000073.1175.metadata.tsv",
            "ast": "https://ftp.ncbi.nlm.nih.gov/pathogen/Results/Staphylococcus_aureus/latest_snps/AMR/PDG000000073.1175.amr.metadata.tsv"
        }
    }
    
    raw_ncbi_dir = os.path.join(config['raw_dir'], "ncbi_pathogen")
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    
    for species, cfg in species_configs.items():
        logging.info(f"Downloading NCBI data for {species}")
        os.makedirs(os.path.join(raw_ncbi_dir, species), exist_ok=True)
        
        targets = [
            (cfg['metadata'], os.path.join(raw_ncbi_dir, species, "metadata.tsv")),
            (cfg['ast'], os.path.join(raw_ncbi_dir, species, "AST.tsv"))
        ]
        
        for url, local_path in targets:
            if os.path.exists(local_path):
                logging.info(f"File {local_path} already exists. Skipping.")
                continue
                
            success = download_file(url, local_path)
            if success:
                append_to_manifest(manifest_path, {
                    "source": "ncbi_pathogen",
                    "species": species,
                    "url": url,
                    "local_path": local_path,
                    "size": os.path.getsize(local_path),
                    "timestamp": datetime.datetime.now().isoformat(),
                    "status": "success"
                })

if __name__ == "__main__":
    main()
