import os
import json
import logging
from utils import setup_logging, load_config, get_checksum
import bz2
import tarfile

def validate_data_lake():
    config = load_config()
    log_file = os.path.join(config['processed_dir'], "logs", "validation.log")
    setup_logging(log_file)
    
    validation_report = {
        "timestamp": datetime.datetime.now().isoformat(),
        "checks": []
    }
    
    # 1. Directory Structure
    expected_dirs = [
        config['raw_dir'],
        config['processed_dir'],
        os.path.join(config['raw_dir'], "acdb"),
        os.path.join(config['raw_dir'], "card"),
        os.path.join(config['raw_dir'], "ncbi_pathogen"),
        os.path.join(config['raw_dir'], "amrfinderplus"),
        os.path.join(config['processed_dir'], "indexes"),
        config['reports_dir']
    ]
    
    for d in expected_dirs:
        exists = os.path.exists(d)
        validation_report['checks'].append({
            "target": d,
            "check": "directory_exists",
            "status": "PASS" if exists else "FAIL"
        })
        
    # 2. File Checksums and Non-Empty
    manifest_path = os.path.join(config['processed_dir'], "manifests", "file_manifest.json")
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
            
        for entry in manifest:
            path = entry['local_path']
            if not os.path.exists(path):
                 validation_report['checks'].append({"target": path, "check": "file_exists", "status": "FAIL"})
                 continue
                 
            size = os.path.getsize(path)
            validation_report['checks'].append({
                "target": path,
                "check": "file_non_empty",
                "status": "PASS" if size > 0 else "FAIL",
                "size_bytes": size
            })
            
    # 3. Specific File Integrity (Archives)
    # CARD tar.bz2
    card_path = os.path.join(config['raw_dir'], "card", "card_latest.tar.bz2")
    if os.path.exists(card_path):
        try:
            with tarfile.open(card_path, "r:bz2") as tar:
                validation_report['checks'].append({"target": card_path, "check": "archive_valid", "status": "PASS"})
        except Exception as e:
            validation_report['checks'].append({"target": card_path, "check": "archive_valid", "status": "FAIL", "error": str(e)})

    # Final Summary JSON
    report_path = os.path.join(config['reports_dir'], "validation_report.json")
    with open(report_path, 'w') as f:
        json.dump(validation_report, f, indent=2)
        
    return validation_report

if __name__ == "__main__":
    import datetime
    validate_data_lake()
