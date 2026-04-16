# Phase 2: Schema Profiling Report

## Overview
Phase 2 completed the semantic analysis of the 11.2+ GB data lake. We characterized the structure, identifiers, and biological context for all 8 major source families.

## Best Candidate Join Keys
| Entity | Key Name(s) | Sources |
|---|---|---|
| **Bacterial Strain** | `biosample`, `genome_id` | NCBI, BV-BRC, AMRFinder |
| **Drug** | `PubChem CID`, `Drug Name` | ACDB, DrugComb, ChEMBL, PubChem |
| **AMR Gene** | `accession`, `gene_symbol` | CARD, AMRFinder, BV-BRC |

## Critical Data Quality Risks
1. **Identifier Heterogeneity**: NCBI uses `target_acc`, BV-BRC uses `genome_id`. Many isolates in NCBI do NOT have corresponding BV-BRC genomic sequences (FNA/GFF), requiring a filtered "high-quality" subset for model training.
2. **Chemical Normalization**: Drug names in ACDB (e.g., "Amoxicillin") must be mapped to CIDs and SMILES using the PubChem master index created in Phase 1.
3. **Biological Vocabulary**: Phenotype names vary (e.g., "Resistant" vs. "R"). A standardization mapping is required before Phase 3.

## Immediate Implications for Phase 3 (Integration)
- We will use the **NCBI Biosample ID** as the "Anchor Key" for bacterial metadata.
- **ACDB** will serve as the primary source for multi-drug synergy labels.
- **BV-BRC Feature Tables** will be parsed to create "Gene Presence/Absence" matrices for ML features.

## Deliverables Generated
- `data/processed/schemas/source_schema_catalog.json` (Machine-readable metadata)
- `data/processed/schemas/source_identifier_candidates.csv` (Join key map)
- 5+ source-specific profiles with CSE-friendly biological translations.
