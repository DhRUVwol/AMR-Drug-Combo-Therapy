import pandas as pd
import numpy as np
import hashlib
import os
import logging
import gc

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

def get_hash(text):
    return hashlib.md5(str(text).encode()).hexdigest()

def normalize(name):
    return str(name).lower().strip()

def integrate_dataset():
    # 1. Load Mapping Data
    logging.info("Loading mapping datasets...")
    labels = pd.read_csv("data/interim/acdb_combo_labels_standardized.csv")
    drug_cw = pd.read_csv("data/interim/drug_name_crosswalk.csv")
    strain_cw = pd.read_csv("data/interim/strain_master_raw_enriched.csv")
    
    # Pre-load inventory list for masking
    drug_inv = pd.read_csv("data/features/drug_feature_matrix.csv", usecols=['drug_key'])['drug_key'].unique()
    strain_inv = pd.read_csv("data/features/strain_feature_matrix.csv", usecols=['strain_key'])['strain_key'].unique()
    
    # 2. Advanced Mapping (Crosswalk + Normalization)
    logging.info("Performing advanced mapping...")
    
    # Drug Mapping Map
    drug_map = dict(zip(drug_cw['raw_name'], drug_cw['canonical_name']))
    drug_conf_map = dict(zip(drug_cw['raw_name'], drug_cw['mapping_confidence']))
    
    # Inventory Map (for normalized fallback)
    inv_norm_map = {normalize(d): d for d in drug_inv}
    
    def map_drug(name):
        # Priority 1: Crosswalk
        if name in drug_map:
            return drug_map[name], drug_conf_map.get(name, 0.5)
        # Priority 2: Normalized inventory match
        norm_name = normalize(name)
        if norm_name in inv_norm_map:
            return inv_norm_map[norm_name], 0.7
        return np.nan, 0.0

    mapped_a = labels['drug_a'].apply(map_drug)
    labels['drug_a_key'] = [m[0] for m in mapped_a]
    labels['drug_a_conf'] = [m[1] for m in mapped_a]
    
    mapped_b = labels['drug_b'].apply(map_drug)
    labels['drug_b_key'] = [m[0] for m in mapped_b]
    labels['drug_b_conf'] = [m[1] for m in mapped_b]
    
    # Strain Mapping
    # Labels 'strain' -> Crosswalk 'raw_strain' -> 'biosample'
    strain_map = dict(zip(strain_cw['raw_strain'], strain_cw['biosample']))
    species_map = dict(zip(strain_cw['raw_strain'], strain_cw['clean_species']))
    
    labels['biosample_key'] = labels['strain'].map(strain_map)
    labels['species_context'] = labels['strain'].map(species_map)
    labels['strain_conf'] = labels['biosample_key'].apply(lambda x: 1.0 if pd.notna(x) else 0.0)
    
    # 3. Sample Keys
    logging.info("Generating sample keys...")
    labels['pair_key'] = labels.apply(lambda row: "_".join(sorted([str(row['drug_a_key']), str(row['drug_b_key'])])), axis=1)
    labels['sample_key'] = (labels['strain'].astype(str) + "_" + labels['pair_key'] + "_" + labels['source'].astype(str)).apply(get_hash)
    
    # 4. Assign Tiers
    logging.info("Assigning tiers...")
    labels['tier'] = 'UNINTEGRATED'
    
    mask_drugs_avail = labels['drug_a_key'].isin(drug_inv) & labels['drug_b_key'].isin(drug_inv)
    mask_strain_avail = labels['biosample_key'].isin(strain_inv)
    
    # Tier 1: STRICT_STRAIN
    mask_strict = mask_drugs_avail & mask_strain_avail & (labels['drug_a_conf'] >= 0.8) & (labels['drug_b_conf'] >= 0.8)
    labels.loc[mask_strict, 'tier'] = 'STRICT_STRAIN'
    
    # Tier 2: RELAXED_STRAIN
    mask_relaxed = (labels['tier'] == 'UNINTEGRATED') & mask_drugs_avail & mask_strain_avail
    labels.loc[mask_relaxed, 'tier'] = 'RELAXED_STRAIN'
    
    # Tier 3: SPECIES_FALLBACK
    mask_species = (labels['tier'] == 'UNINTEGRATED') & mask_drugs_avail & labels['species_context'].notna()
    labels.loc[mask_species, 'tier'] = 'SPECIES_FALLBACK'
    
    # Tier 4: LABEL_ONLY_COMBO
    mask_label_only = (labels['tier'] == 'UNINTEGRATED') & mask_drugs_avail
    labels.loc[mask_label_only, 'tier'] = 'LABEL_ONLY_COMBO'
    
    # 5. Staged Merging and Feature Exports
    logging.info("Saving metadata tables...")
    os.makedirs("data/processed", exist_ok=True)
    
    labels[['sample_key', 'drug_a_conf', 'drug_b_conf', 'strain_conf', 'tier']].to_csv("data/processed/sample_quality_scores.csv", index=False)
    labels[['sample_key', 'source', 'drug_a', 'drug_b', 'strain', 'drug_a_key', 'drug_b_key', 'biosample_key', 'tier']].to_csv("data/processed/sample_provenance_table.csv", index=False)
    
    logging.info("Loading feature matrices...")
    drug_features = pd.read_csv("data/features/drug_feature_matrix.csv").set_index('drug_key')
    strain_features = pd.read_csv("data/features/strain_feature_matrix.csv").set_index('strain_key')

    # Save Summaries
    labels['tier'].value_counts().reset_index().to_csv("data/processed/integration_reconciliation_summary.csv", index=False)
    
    tiers = ['STRICT_STRAIN', 'RELAXED_STRAIN', 'SPECIES_FALLBACK', 'LABEL_ONLY_COMBO']
    all_integrated_list = []
    
    for t in tiers:
        logging.info(f"Processing tier: {t}")
        subset = labels[labels['tier'] == t].copy()
        if subset.empty:
            logging.warning(f"Tier {t} is empty. Creating empty file.")
            pd.DataFrame(columns=labels.columns).to_csv(f"data/processed/integrated_samples_{t.lower()}.csv", index=False)
            continue
            
        # Join Drug A
        subset = subset.join(drug_features.add_prefix('drug_a_'), on='drug_a_key')
        # Join Drug B
        subset = subset.join(drug_features.add_prefix('drug_b_'), on='drug_b_key')
        # Join Strain
        if t in ['STRICT_STRAIN', 'RELAXED_STRAIN']:
            subset = subset.join(strain_features.add_prefix('strain_'), on='biosample_key')
            
        subset.to_csv(f"data/processed/integrated_samples_{t.lower()}.csv", index=False)
        
        # ML Matrix
        feat_cols = [c for c in subset.columns if c.startswith(('drug_a_', 'drug_b_', 'strain_')) or c in ['sample_key', 'standard_label']]
        subset[feat_cols].to_parquet(f"data/processed/ml_matrix_{t.lower()}.parquet", index=False)
        
        all_integrated_list.append(subset)
        del subset
        gc.collect()

    # 6. Final Global Files
    logging.info("Finalizing global files...")
    df_all = pd.concat(all_integrated_list) if all_integrated_list else pd.DataFrame(columns=labels.columns)
    df_all.to_csv("data/processed/integrated_samples_all.csv", index=False)
    df_all.to_parquet("data/processed/integrated_samples_all.parquet", index=False)
    
    # Missing Feature Patterns & Presence matrix
    presence = pd.DataFrame({'sample_key': labels['sample_key']})
    presence['has_drug_a'] = labels['drug_a_key'].isin(drug_inv)
    presence['has_drug_b'] = labels['drug_b_key'].isin(drug_inv)
    presence['has_strain'] = labels['biosample_key'].isin(strain_inv)
    presence.to_csv("data/processed/feature_family_presence_matrix.csv", index=False)
    presence[['has_drug_a', 'has_drug_b', 'has_strain']].value_counts().reset_index().to_csv("data/processed/missing_feature_patterns.csv", index=False)

    # Unintegrated
    labels[labels['tier'] == 'UNINTEGRATED'].to_csv("data/processed/unintegrated_records.csv", index=False)
    
    # Pair Level Summary
    labels.groupby('pair_key').size().reset_index(name='n_samples').to_csv("data/processed/pair_level_summary.csv", index=False)

    logging.info("Phase 6 Integration Complete.")

if __name__ == "__main__":
    integrate_dataset()
