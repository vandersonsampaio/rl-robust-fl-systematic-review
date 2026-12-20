# Outputs

- `generated_tables_and_figures/paper_tables/` and `paper_figures/` hold the LaTeX tables and TikZ/pgfplots figures of the revised paper (December 2026, after amendment A30), without revision marks.
- `generated_tables_and_figures/from_repository/` holds the tables (CSV and Markdown) and figures (CSV and SVG) regenerated from the data in this repository by `scripts/tables.py` and `scripts/figures.py`.
- `generated_tables_and_figures/synthesis_summary_pt.md` is the synthesis report produced by `scripts/pipeline/sintese.py` (in Portuguese), with the per-study RQ2 table and the quality map. It also predates amendment A28; the current outcome codes are in `from_repository/rq2_closest_comparisons.csv`.
