# Inputs of the supplementary tables

This folder holds the files that `scripts/supplement_tables.py` reads in addition to the CSVs of the other folders. The supplementary material itself is `Supplementary Material.pdf`, in the repository root.

| file or folder | content |
|---|---|
| `translations/` | English renderings of the Portuguese free-text fields shown in the PDF, one row per study id (RQ2 comparisons, stage-2 exclusion reasons, RQ7 findings, non-RL adaptive defenses); the CSVs in `extraction/` and `screening/` remain the record of reference |
| `data/paper_reference_numbers.csv` | numbered reference of each study in the article, matched by DOI, arXiv id or title against the reference list of the submitted version; empty when the study is not cited in the article |
| `data/extra_study_metadata.csv` | identification of the canonical readings (`C-`) and snowballing works (`SB-01`, `SB-02`, `SB-05` to `SB-09`, `SB-11`, `SB-12`), which are not in `screening/records.csv` |
| `data/author_supplements.csv` | authors of arXiv records whose export has no author field, taken from the article's reference list |

## Running the script

```
python scripts/supplement_tables.py          # from the repository root
```

It writes the tables of the PDF as LaTeX fragments to `supplementary/generated/` (created when the script runs, not versioned) and the study index to `extraction/study_index.csv`.

If the article's reference numbering changes, `data/paper_reference_numbers.csv` must be updated first.
