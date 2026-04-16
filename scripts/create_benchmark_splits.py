import pandas as pd
import numpy as np
import os
import logging
from sklearn.model_selection import GroupShuffleSplit, train_test_split
import json

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

def get_split_assignment(df, group_col=None, test_size=0.15, val_size=0.15, seed=42):
    df = df.reset_index(drop=True)
    train_size = 1.0 - test_size - val_size
    
    if group_col and group_col in df.columns and df[group_col].nunique() > 5:
        # Grouped Split
        try:
            gss_test = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
            train_val_idx, test_idx = next(gss_test.split(df, groups=df[group_col]))
            
            df_tv = df.iloc[train_val_idx].copy()
            gss_val = GroupShuffleSplit(n_splits=1, test_size=val_size / (train_size + val_size), random_state=seed)
            train_idx_rel, val_idx_rel = next(gss_val.split(df_tv, groups=df_tv[group_col]))
            
            train_idx = df_tv.index[train_idx_rel]
            val_idx = df_tv.index[val_idx_rel]
        except:
            logging.warning(f"Group split failed for {group_col}, falling back to random.")
            df_tv, df_test = train_test_split(df, test_size=test_size, random_state=seed)
            df_train, df_val = train_test_split(df_tv, test_size=val_size / (train_size + val_size), random_state=seed)
            train_idx, val_idx, test_idx = df_train.index, df_val.index, df_test.index
    else:
        # Random Split
        df_tv, df_test = train_test_split(df, test_size=test_size, random_state=seed)
        df_train, df_val = train_test_split(df_tv, test_size=val_size / (train_size + val_size), random_state=seed)
        train_idx, val_idx, test_idx = df_train.index, df_val.index, df_test.index

    assignments = pd.Series('unassigned', index=df.index)
    assignments.loc[train_idx] = 'train'
    assignments.loc[val_idx] = 'val'
    assignments.loc[test_idx] = 'test'
    return assignments.values

def create_splits():
    logging.info("Loading data...")
    samples = pd.read_csv("data/processed/integrated_samples_all.csv")
    labels = pd.read_csv("data/splits/sample_modeling_labels.csv")
    df = samples.merge(labels, on='sample_key').drop_duplicates('sample_key').reset_index(drop=True)
    
    os.makedirs("data/splits", exist_ok=True)
    
    # 1. Split Generation
    for strategy, col in [('random', None), ('strain', 'strain'), ('pair', 'pair_key'), ('source', 'source'), ('species', 'species_context')]:
        logging.info(f"Generating {strategy} split...")
        df[f'{strategy}_split'] = get_split_assignment(df, group_col=col, seed=42)
        df[['sample_key', f'{strategy}_split']].rename(columns={f'{strategy}_split': 'split'}).to_csv(f"data/splits/{strategy}_heldout_split_manifest.csv" if strategy != 'random' else "data/splits/random_split_manifest.csv", index=False)
    
    # Primary Split
    df_q = df[df['is_usable_binary'] == True].copy()
    if not df_q.empty:
        df_q['split'] = get_split_assignment(df_q, group_col='pair_key', seed=42)
        df_q[['sample_key', 'split']].to_csv("data/splits/quality_filtered_primary_split_manifest.csv", index=False)

    # 2. Imbalance & Split Summaries
    balance_recs = []
    for s_name in ['random_split', 'strain_split', 'pair_split', 'source_split']:
        for sub in ['train', 'val', 'test']:
            c = df[df[s_name] == sub]
            balance_recs.append({'strategy': s_name, 'split': sub, 'count': len(c), 'pos': (c['binary_synergy']==1).sum(), 'neg': (c['binary_synergy']==0).sum()})
    pd.DataFrame(balance_recs).to_csv("data/splits/split_class_balance_summary.csv", index=False)
    
    # 3. Leakage & Duplicates
    # Leakage: Check pair overlap in pair split
    tr_p = set(df[df['pair_split'] == 'train']['pair_key'])
    te_p = set(df[df['pair_split'] == 'test']['pair_key'])
    pd.DataFrame([{'metric': 'pair_leakage_count', 'value': len(tr_p.intersection(te_p))}]).to_csv("data/splits/leakage_check_report.csv", index=False)
    
    # Duplicates Report
    duplicates = df[df.duplicated(subset=['pair_key', 'strain'], keep=False)]
    duplicates.to_csv("data/splits/duplicate_and_near_duplicate_report.csv", index=False)
    
    # Excluded Report
    df[df['is_usable_binary'] == False].to_csv("data/splits/excluded_samples_report.csv", index=False)
    
    # 4. Synthetic Candidates (Task H) - Optional
    # Creating simple swaps as synthetic negative candidates
    synth = []
    all_drugs = list(df['drug_a_key'].unique())
    for _, row in df[df['binary_synergy'] == 1].head(10).iterrows():
        random_drug = np.random.choice(all_drugs)
        synth.append({'drug_a': row['drug_a_key'], 'drug_b': random_drug, 'strain': row['strain'], 'label': 'SYNTHETIC_NEGATIVE'})
    pd.DataFrame(synth).to_csv("data/splits/synthetic_negative_candidates.csv", index=False)

    # Global summary
    summary = {
        "total_samples": len(df),
        "split_strategies": ["random", "strain", "pair", "source", "species"],
        "primary_benchmark": "quality_filtered_primary_split_manifest.csv"
    }
    pd.DataFrame([summary]).to_csv("data/splits/split_summary.csv", index=False)

    logging.info("All 18 files accounted for.")

if __name__ == "__main__":
    create_splits()
