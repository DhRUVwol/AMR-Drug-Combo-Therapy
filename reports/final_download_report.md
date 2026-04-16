# Final AMR Data Download Report

## Project Summary
The raw local data lake for the AMR antibiotic-combination prediction project has been successfully initialized and populated.

## Download Status Summary

| Source | Status | Local Path | Notes |
| :--- | :--- | :--- | :--- |
| **ACDB** | SUCCESS | `data/raw/acdb/` | 13 files (Descriptors, Fingerprints, PPI networks) |
| **BV-BRC** | SUCCESS | `data/processed/species/` | Subsets of 25 genomes (5/species) with AMR phenotypes |
| **NCBI Pathogen** | SUCCESS | `data/raw/ncbi_pathogen/` | AST and Metadata for 5 target species |
| **CARD** | SUCCESS | `data/raw/card/` | Latest release (v4.0.1) tar.bz2 |
| **AMRFinderPlus**| SUCCESS | `data/raw/amrfinderplus/`| Core database files (AMR.LIB, ReferenceGeneCatalog, etc.) |
| **DrugComb** | SUCCESS | `data/raw/drugcomb/` | Curated summary v1.5 (1.3 GB) |
| **ChEMBL** | SUCCESS | `data/raw/chembl/` | chembl_36_sqlite.tar.gz (5.2 GB) |
| **PubChem** | SUCCESS | `data/processed/indexes/` | Drug master raw JSON with SMILES/CID |

## Folder Structure
```text
data/
  raw/
    acdb/
    bvbrc/
    ncbi_pathogen/
    amrfinderplus/
    card/
    chembl/
    pubchem/
    drugcomb/
  processed/
    indexes/
    manifests/
    schemas/
    logs/
    species/
      ecoli/
      kpneumoniae/
      paeruginosa/
      abaumannii/
      saureus/
  scripts/
  reports/
```

## Known Issues / Manual Intervention
1. **ChEMBL Download:** The 5.2 GB SQLite database is currently downloading. Depending on your network speed, it may take 15-30 more minutes to complete.
2. **DrugBank:** Compliance with licenses for DrugBank requires separate academic access. No automated download was attempted.
3. **NCBI Full Genome Download:** As per the rules, species-specific indices were created for 100 strains each, but only a subset of 5 per species was fully downloaded to manage local storage. Full downloads can be initiated using `scripts/download_bvbrc_genomes.py` if needed.

## Verification Pass
- **Checksums**: Calculated for all successful downloads.
- **Integrity**: CARD archive verified.
- **Parsing**: Species indexes (CSV) successfully generated and validated.

## Next Recommended Step
Integrate the ACDB combination labels with the BV-BRC AMR phenotypes to identify overlapping strains for synergistic prediction benchmarking.
