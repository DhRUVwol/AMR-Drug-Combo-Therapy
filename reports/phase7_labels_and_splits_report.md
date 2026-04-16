# Phase 7: Labels and Splits Report

## Executive Summary
Phase 7 has finalized the modeling targets and benchmark splits for the antibiotic-combination prediction project. We have transitioned from descriptive metadata to research-grade modeling labels, implementing rigorous leakage-aware split strategies to ensure the scientific validity of downstream models.

## Label Definitions & Task Design
We have defined three distinct modeling tasks based on standardized ZIP synergy scores. 

| Task | Positive (Class 1) | Negative (Class 0) | Excluded |
|---|---|---|---|
| **BINARY_SYNERGY** | ZIP > 5.0 | ZIP < -5.0 | [-5.0, 5.0] |
| **MULTICLASS** | Synergy (>5) | Antagonistic (<-5) | Neutral (Neutral) |
| **EFFECTIVENESS** | ZIP > 0.0 | ZIP ≤ 0.0 | None |

### Label Audit
- **Total Integrated Samples**: 367 unique context records.
- **Distribution**: 
    - **Synergy**: 39 (10.6%)
    - **Neutral**: 124 (33.8%)
    - **Antagonistic**: 204 (55.6%)
- **Imbalance Risk**: High. The dataset is significantly skewed towards non-synergistic interactions. Modeling should prioritize precision-recall curves over accuracy.

## Split Strategies & Leakage Control
We have implemented 6 splitting strategies to test different generalization capabilities.

1. **RANDOM_SPLIT**: Stratified random baseline.
2. **PAIR_HELD_OUT_SPLIT**: Ensures drug combinations in the test set never appeared in training.
3. **STRAIN_HELD_OUT_SPLIT**: Evaluates generalization to novel bacterial isolates.
4. **SOURCE_HELD_OUT_SPLIT**: Detects study-specific biases.
5. **SPECIES_HELD_OUT_SPLIT**: Tests species-level generalization.
6. **QUALITY_FILTERED_PRIMARY**: Our recommended benchmark using high-precision labels and pair-held-out logic.

### Leakage Analysis Results
| Metric | Result | Action Taken |
|---|---|---|
| **Pair Spillage** | 0 overlapping pairs | Verified canonical sorted key hold-out. |
| **Source Bias** | Significant study-specific splits | Implemented `source_heldout` strategy. |
| **Replicate Leakage**| Resolved | Averaged synergy scores across replicates. |

## Recommendations for Phase 8 (Modeling)
- **Primary Benchmark**: Use `data/splits/quality_filtered_primary_split_manifest.csv` as the gold-standard test set.
- **Evaluation Priority**: Due to class imbalance (10% positive), the target metric must be **PR-AUC (Precision-Recall Area Under Curve)**.
- **Synthetics**: Use `data/splits/synthetic_negative_candidates.csv` ONLY for exploratory model robustness testing, not for primary benchmarking.

## Benchmark Artifacts
All manifests and reports are available in `data/splits/`.
