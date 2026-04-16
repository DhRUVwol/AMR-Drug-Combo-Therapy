import pandas as pd
import os

interim_dir = "data/interim"
drug_cw = pd.read_csv(os.path.join(interim_dir, "drug_name_crosswalk.csv"))
strain_cw = pd.read_csv(os.path.join(interim_dir, "strain_master_raw_enriched.csv"))

# Flag manual review candidates
# Confidence < 0.7 or specific flags
drug_review = drug_cw[drug_cw['mapping_confidence'] < 0.7]
drug_review.to_csv(os.path.join(interim_dir, "manual_review_candidates_drugs.csv"), index=False)

# Strains: biosample missing
strain_review = strain_cw[strain_cw['biosample'].isna() | (strain_cw['biosample'] == "")]
strain_review.to_csv(os.path.join(interim_dir, "manual_review_candidates_strains.csv"), index=False)

print(f"Generated review candidates: {len(drug_review)} drugs, {len(strain_review)} strains.")
