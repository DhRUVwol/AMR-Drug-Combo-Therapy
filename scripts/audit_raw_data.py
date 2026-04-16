import os
import json
import hashlib
import logging
import datetime
import tarfile
import zipfile
import bz2
import pandas as pd
import yaml
from tqdm import tqdm

# Setup logging
def setup_audit_logging(log_dir):
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"audit_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

def get_sha256(file_path):
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(65536), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except Exception as e:
        logging.error(f"Error checksumming {file_path}: {e}")
        return None

def detect_file_type(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext in ['.csv', '.tsv', '.txt']:
        return 'tabular'
    elif ext in ['.fna', '.fasta', '.fa', '.faa']:
        return 'fasta'
    elif ext in ['.gff', '.gff3', '.gtf']:
        return 'genomic_annotation'
    elif ext in ['.json']:
        return 'json'
    elif ext in ['.gz', '.bz2', '.zip', '.tar', '.tgz']:
        return 'archive'
    elif ext in ['.yaml', '.yml']:
        return 'yaml'
    return 'other'

def test_archive(file_path):
    try:
        if file_path.endswith('.zip'):
            with zipfile.ZipFile(file_path, 'r') as z:
                z.testzip()
        elif file_path.endswith('.tar.gz') or file_path.endswith('.tgz') or file_path.endswith('.tar'):
            with tarfile.open(file_path, 'r') as t:
                t.getmembers()
        elif file_path.endswith('.bz2'):
            with bz2.open(file_path, 'rb') as b:
                b.read(1024)
        return True, "Success"
    except Exception as e:
        return False, str(e)

def test_tabular(file_path):
    try:
        ext = os.path.splitext(file_path)[1].lower()
        sep = '\t' if ext == '.tsv' else ','
        # Try a tiny read
        df = pd.read_csv(file_path, sep=sep, nrows=5)
        return True, f"Success, cols: {list(df.columns)}"
    except Exception as e:
        # Retry with different separator if failed
        try:
             df = pd.read_csv(file_path, sep=None, nrows=5, engine='python')
             return True, f"Success (auto-sep), cols: {list(df.columns)}"
        except:
             return False, str(e)

def run_audit(config):
    raw_dir = config['paths']['raw_dir']
    manifest = []
    duplicates = []
    suspicious = []
    archive_verification = []
    tabular_checks = []
    
    seen_hashes = {}
    
    logging.info(f"Scanning directory: {raw_dir}")
    all_files = []
    for root, dirs, files in os.walk(raw_dir):
        for f in files:
            all_files.append(os.path.join(root, f))
            
    for file_path in tqdm(all_files, desc="Auditing files"):
        rel_path = os.path.relpath(file_path, raw_dir)
        source_bucket = rel_path.split(os.sep)[0] if os.sep in rel_path else "root"
        size = os.path.getsize(file_path)
        mtime = datetime.datetime.fromtimestamp(os.path.getmtime(file_path)).isoformat()
        checksum = get_sha256(file_path)
        ftype = detect_file_type(file_path)
        
        entry = {
            "abs_path": os.path.abspath(file_path),
            "rel_path": rel_path,
            "file_name": os.path.basename(file_path),
            "source": source_bucket,
            "extension": os.path.splitext(file_path)[1],
            "size_bytes": size,
            "modified_at": mtime,
            "checksum_sha256": checksum,
            "detected_type": ftype
        }
        
        # Duplicate detection
        if checksum:
            if checksum in seen_hashes:
                duplicates.append({
                    "original": seen_hashes[checksum],
                    "duplicate": rel_path,
                    "checksum": checksum
                })
                entry["is_duplicate"] = True
            else:
                seen_hashes[checksum] = rel_path
                entry["is_duplicate"] = False
        
        # Suspicious files
        if size == 0:
            suspicious.append({"path": rel_path, "reason": "Empty file (0 bytes)"})
        elif size < 100:
             suspicious.append({"path": rel_path, "reason": "Suspiciously small (<100 bytes)"})
             
        # Content checks
        parseable = "N/A"
        if ftype == 'archive':
            ok, msg = test_archive(file_path)
            archive_verification.append({"path": rel_path, "valid": ok, "message": msg})
            parseable = str(ok)
        elif ftype == 'tabular' and size > 0:
            ok, msg = test_tabular(file_path)
            tabular_checks.append({"path": rel_path, "valid": ok, "message": msg})
            parseable = str(ok)
        elif ftype == 'json' and size > 0:
            try:
                with open(file_path, 'r') as fj:
                    json.load(fj)
                parseable = "True"
            except Exception as e:
                parseable = f"False: {e}"
        
        entry["is_parseable"] = parseable
        manifest.append(entry)

    # Save outputs
    df_manifest = pd.DataFrame(manifest)
    os.makedirs(os.path.dirname(config['audit']['manifest_csv']), exist_ok=True)
    df_manifest.to_csv(config['audit']['manifest_csv'], index=False)
    df_manifest.to_parquet(config['audit']['manifest_parquet'], index=False)
    
    pd.DataFrame(duplicates).to_csv(config['audit']['duplicates_csv'], index=False)
    pd.DataFrame(suspicious).to_csv(config['audit']['suspicious_csv'], index=False)
    pd.DataFrame(archive_verification).to_csv(config['audit']['archive_validation_csv'], index=False)
    pd.DataFrame(tabular_checks).to_csv(config['audit']['tabular_parse_csv'], index=False)
    
    # Source Summary
    summary = df_manifest.groupby('source').size().reset_index(name='file_count')
    summary_size = df_manifest.groupby('source')['size_bytes'].sum().reset_index(name='total_size_bytes')
    summary = summary.merge(summary_size, on='source')
    summary.to_csv(config['audit']['summary_csv'], index=False)
    
    # MD Audit Report
    with open(config['audit']['audit_report_md'], 'w') as f:
        f.write("# Raw Data Audit Report\n\n")
        f.write(f"Audit timestamp: {datetime.datetime.now().isoformat()}\n\n")
        f.write(f"Total files audited: {len(manifest)}\n")
        f.write(f"Total size: {df_manifest['size_bytes'].sum() / (1024**3):.2f} GB\n\n")
        f.write("## Source Summary\n")
        f.write(summary.to_markdown(index=False))
        f.write("\n\n## Potential Risks\n")
        f.write(f"- Duplicates detected: {len(duplicates)}\n")
        f.write(f"- Empty/Suspicious files: {len(suspicious)}\n")
        f.write(f"- Failed archive opens: {len([x for x in archive_verification if not x['valid']])}\n")
        f.write(f"- Failed tabular parses: {len([x for x in tabular_checks if not x['valid']])}\n")

    with open(config['audit']['audit_report_json'], 'w') as f:
        json.dump({
            "summary": {
                "total_files": len(manifest),
                "total_size_gb": df_manifest['size_bytes'].sum() / (1024**3),
                "duplicate_count": len(duplicates),
                "suspicious_count": len(suspicious)
            },
            "sources": summary.to_dict(orient='records')
        }, f, indent=2)

    logging.info("Audit completed successfully.")

if __name__ == "__main__":
    with open("configs/project_config.yaml", "r") as f:
        config = yaml.safe_load(f)
    setup_audit_logging(config['paths']['logs_dir'])
    run_audit(config)
