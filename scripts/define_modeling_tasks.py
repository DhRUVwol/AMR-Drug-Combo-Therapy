import pandas as pd
import numpy as np
import os
import json
import logging

# Setup logging
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler("logs/label_definition.log"),
        logging.StreamHandler()
    ]
)

def define_tasks():
    input_path = "data/processed/integrated_samples_all.csv"
    if not os.path.exists(input_path):
        logging.error(f"Input file not found: {input_path}")
        return

    logging.info("Loading integrated samples...")
    df = pd.read_csv(input_path)
    
    if df.empty:
        logging.warning("Integrated samples file is empty. Cannot define tasks.")
        return

    # [FIX] Deduplicate replicates before defining labels
    logging.info("Averaging replicates for identical sample contexts...")
    # Group by key columns to preserve them
    context_cols = ['sample_key', 'pair_key', 'strain', 'source', 'drug_a_key', 'drug_b_key', 'biosample_key', 'species_context']
    context_cols = [c for c in context_cols if c in df.columns]
    
    # Average the synergy scores
    df_dedup = df.groupby(context_cols, dropna=False).agg({'standard_label': 'mean'}).reset_index()
    logging.info(f"Deduplicated {len(df)} samples into {len(df_dedup)} unique context records.")
    df = df_dedup

    # 1. Define Modeling Tasks
    logging.info("Defining modeling labels based on averaged ZIP synergy scores...")
    
    df['binary_synergy'] = np.nan
    df.loc[df['standard_label'] > 5.0, 'binary_synergy'] = 1
    df.loc[df['standard_label'] < -5.0, 'binary_synergy'] = 0
    
    df['multiclass_label'] = 'Neutral'
    df.loc[df['standard_label'] > 5.0, 'multiclass_label'] = 'Synergy'
    df.loc[df['standard_label'] < -5.0, 'multiclass_label'] = 'Antagonistic'
    
    df['is_effective'] = (df['standard_label'] > 0).astype(int)
    df['is_usable_binary'] = df['binary_synergy'].notna()
    
    # 2. Export Modeling Labels
    os.makedirs("data/splits", exist_ok=True)
    modeling_labels = df[['sample_key', 'standard_label', 'binary_synergy', 'multiclass_label', 'is_effective', 'is_usable_binary']]
    modeling_labels.to_csv("data/splits/sample_modeling_labels.csv", index=False)
    logging.info(f"Saved {len(modeling_labels)} unique modeling labels.")

    # 3. Generate Summaries
    dist = df['multiclass_label'].value_counts().reset_index()
    dist.columns = ['class', 'count']
    dist['percentage'] = (dist['count'] / len(df)) * 100
    dist.to_csv("data/splits/label_distribution_summary.csv", index=False)
    
    # Task Defs
    task_defs = {
        "BINARY_SYNERGY": {
            "positive_criteria": "ZIP score > 5.0",
            "negative_criteria": "ZIP score < -5.0",
            "excluded_criteria": "ZIP score in [-5, 5]",
            "note": "Averaged across study replicates."
        },
        "MULTICLASS_INTERACTION": {
            "classes": ["Synergy", "Neutral", "Antagonistic"]
        }
    }
    with open("data/splits/label_task_definitions.json", "w") as f:
        json.dump(task_defs, f, indent=4)

    # Label Ambiguity Report
    ambiguous = df[(df['standard_label'].abs() > 4.5) & (df['standard_label'].abs() < 5.5)]
    ambiguous[['sample_key', 'standard_label', 'multiclass_label']].to_csv("data/splits/label_ambiguity_report.csv", index=False)

    logging.info("Label task definition complete.")

if __name__ == "__main__":
    define_tasks()
