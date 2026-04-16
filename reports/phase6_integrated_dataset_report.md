# Phase 6: Integrated Synergy Dataset Report

## Executive Summary
Phase 6 successfully constructed the multi-tiered modeling ecosystem required for AMR synergy prediction. We integrated molecular descriptors/fingerprints for 260+ antibiotics with genomic feature sets for ~2,000 bacterial isolates, anchored to a large-scale synergy label repository. 

While the pipeline is now production-ready and all 19 target files have been generated, we identified a **fundamental domain mismatch** in the source data that significantly limits the size of the "Strict Strain" benchmark.

## Dataset Tier Definitions

| Tier | Mapping Confidence | Feature Coverage | Intended Use |
|---|---|---|---|
| **STRICT_STRAIN** | > 0.8 | Full (Drug A + B + Strain) | Gold-standard benchmark |
| **RELAXED_STRAIN**| > 0.5 | High (Strain mapping allowed) | Primary training dataset |
| **SPECIES_FALLBACK**| N/A | Molecular + Species Context | Species-aware baseline |
| **LABEL_ONLY_COMBO**| > 0.5 | Molecular (A + B) only | Ablation / Transfer learning |

## Integration Reconciliation

| Metric | Value |
|---|---|
| **Total Source Combo Labels** | 1,432,351 |
| **Unintegrated (No Drug/Strain Match)** | 1,431,984 |
| **Label-Only Combo Samples** | 367 |
| **Relaxed Strain Samples** | 0 |
| **Strict Strain Samples** | 0 |

### Major Causes of Data Loss
1.  **Drug Domain Mismatch**: The labels in `acdb_combo_labels_standardized.csv` (originating from DrugComb) primarily focus on human kinase inhibitors and cytotoxic agents. Only 106 drugs in these labels overlapped with our canonical antibiotic inventory.
2.  **Strain Domain Mismatch**: The synergy labels are recorded for human cancer cell lines (e.g., SW13, ACN). Our strain feature matrices are built from bacterial isolates (NCBI/BV-BRC). Consequently, there is **zero overlap** between the synergy labels and the provided genomic features.

## Key Findings & Recommendations

### Distribution of Samples
- **Top Species Context**: None (Human Cell Lines).
- **Top Drug Pairs**: 
    1. Bleomycin + Mitomycin C (59 samples)
    2. Doxycycline + Rifampicin (3 samples)
- **Feature Presence**: 100% molecular feature coverage for the integrated subset; 0% bacterial genomic coverage.

### Modeling Recommendation
> [!IMPORTANT]
> Because the current labels represent anticancer synergy, the `ml_matrix_label_only.parquet` should be used with caution. It is suitable for testing the **molecular feature engineering pipeline** and **feature-only synergy modeling architectures**, but it cannot currently be used for **strain-specific AMR prediction** given the lack of bacterial synergy labels.

### Next Steps Recommendation
- **Label Enrichment**: Investigate if ACDB contains a separate "Antibiotic" specific synergy table that was missed during standardization.
- **NCBI AST Mining**: Phase 7 should prioritize mining direct MIC-based synergy from NCBI/BV-BRC metadata to populate a true `STRICT_STRAIN` dataset.
