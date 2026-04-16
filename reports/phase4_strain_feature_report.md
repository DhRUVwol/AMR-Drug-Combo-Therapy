# Phase 4: Strain Feature Engineering Report

## Executive Summary
Phase 4 has successfully transformed raw biological data into a structured, ML-ready feature matrix for 3,992 bacterial strains. We have focused on interpretable, biology-aware features suitable for research publication.

## Feature Matrix Statistics
- **Total Strains**: 3,992
- **Total Features**: 60
- **Feature Families**:
    - **AMR Genes / Families** (`pgfam_`, `gene_`): 17 features.
    - **Monotherapy Phenotypes** (`pheno_`): 42 features.
    - **Metadata**: [Species, Strain Key].

## Key Features Identified
Top AMR mechanisms and phenotypes captured:
- **Gene Families**: `pgfam_PLF_587_00000001` (Common in Klebsiella), `gene_oxacillinase`.
- **Monotherapy Tags**: Resistance profiles for `amoxicillin`, `ciprofloxacin`, `meropenem`, etc.

## Data Quality & Sparsity
- **Phenotype Coverage**: ~85% of strains have at least 5 known AST results.
- **Genomic Coverage**: Strains with BV-BRC features have robust gene-level descriptors. Strains missing genomes (species-level fallback) currently have zero-filled genomic features but retain phenotype profiles.
- **Sparsity**: The gene matrix is sparse (as expected in biological systems), while the phenotype matrix is more densely populated.

## Implications for Phase 5 (Chemical Features)
- The strain feature matrix is ready to be joined with drug-side chemical features (SMILES/Fingerprints) to form the final (Drug A, Drug B, Strain) training triples.

## Execution Meta
- **Pipeline**: `scripts/engineer_strain_features.py`
- **Output**: `data/features/strain_feature_matrix.csv`
- **Dictionary**: `data/features/strain_feature_dictionary.csv`
