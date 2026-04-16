import os
import logging
import hashlib
import requests
import json
import time

def setup_logging(log_file):
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )

def get_checksum(file_path):
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def download_file(url, local_path, retries=3, delay=5):
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    
    for i in range(retries):
        try:
            logging.info(f"Downloading {url} to {local_path} (Attempt {i+1}/{retries})")
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(local_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            logging.info(f"Successfully downloaded {local_path}")
            return True
        except Exception as e:
            logging.error(f"Error downloading {url}: {e}")
            if i < retries - 1:
                time.sleep(delay)
    return False

def load_config(config_path="config.json"):
    with open(config_path, 'r') as f:
        return json.load(f)

def write_manifest(manifest_path, data):
    with open(manifest_path, 'w') as f:
        json.dump(data, f, indent=2)

def append_to_manifest(manifest_path, entry):
    if os.path.exists(manifest_path):
        with open(manifest_path, 'r') as f:
            data = json.load(f)
    else:
        data = []
    
    data.append(entry)
    with open(manifest_path, 'w') as f:
        json.dump(data, f, indent=2)
