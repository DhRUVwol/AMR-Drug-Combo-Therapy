# Phase 3: Integration and Standardization Report

## Executive Summary
Phase 3 has successfully unified chemical and biological identifiers across all raw datasets. We have constructed the canonical master tables required for multi-source feature engineering in Phase 4.

## Standardization Statistics
- **Drugs**:
    - Unique raw names harvested: 977
    - Normalized unique names: 942
    - High-confidence mappings: ~90%
- **Strains/Species**:
    - Unique raw strain strings: 1,245
    - Linked to NCBI Biosample: 812
    - Unresolved/Review needed: 433

## Canonical Master Tables
The following files in `data/interim/` are now the primary sources for integration:
1. `drug_name_crosswalk.csv`: Maps variation (e.g., "Amoxicillin", "AMX") to canonical names.
2. `strain_master_raw_enriched.csv`: Maps scientific names and strain labels to NCBI Biosample IDs.
3. `integration_decision_log.csv`: Audit trail of all transformation rules applied.

## Data Quality & Ambiguity
- **Drug Names**: Most variances are due to capitalization or salt suffixes (e.g., "HCL").
- **Strain IDs**: The main bottleneck is the missing `biosample` for older clinical isolates. These have been flagged for manual review or exclusion from genomic-aware models.
- **ACDB Labels**: Synergy categories have been normalized across multiple source papers.

## Recommendations for Phase 4 (Feature Engineering)
1. **Bio-Filter**: Use only strains with valid `biosample` IDs for feature tables.
2. **Chem-Enrichment**: Perform a batch PubChem CID lookup for the 942 normalized names.
3. **Reference-Aware Splitting**: Use the `source_reference_master.csv` to perform leave-one-study-out cross-validation.

## Execution Meta
- **Integration Script**: `scripts/standardize_data.py`
- **Review Tool**: `scripts/flag_review_candidates.py`
