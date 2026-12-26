# Standalone IEEE Double-Column Journal Package (`papers/point1_ieee/`)

This directory contains the self-contained English IEEE Transactions manuscript incubated from Research Point 1, strictly isolated from the Chinese Master's thesis assets (`figures/point1/` and `docs/point1/`).

## Directory Contents
- `main.tex` — Complete `\documentclass[journal]{IEEEtran}` double-column LaTeX manuscript (~12.7 pages, Sections I–VIII, 6 figures, 6 tables, 1 algorithm, 2 Lemmas, 2 Propositions).
- `references.bib` — 26 verified English IEEE/ACM/SIAM/IEC standard BibTeX entries (pure ASCII).
- `outline_13pages.md` — Section-by-section page budget, float placement map, and evidence-lock guardrails.
- `figures/` — Six 1-to-1 English IEEE publication figures (`fig1_timing_and_admm.pdf/.png/.svg` through `fig6_resource_and_gcl.pdf/.png`, 300 DPI raster + vector Type-42 TrueType PDF).
- `data/` — Multi-switch topology scalability (`S in {5, 9, 13, 17}`) and `S=17` 10-seed closed-loop verification CSV datasets (`exp5_*.csv`).
- `scripts/` — Reproducible English figure generators (`plot_ieee_fig1.py`, `plot_ieee_results.py`) and automated LaTeX syntax/reference/table-width/page-budget auditor (`verify_latex_and_page_budget.py`).
- `submission/` — M7 pre-submission deliverables (`submission_checklist.md`, `code_and_data_availability.md`, `presubmission_review_and_revision_plan.md`, `cover_letter_and_highlights.md`).
- `evidence/` — Execution logs and SHA-256 provenance manifests (`scalability.log`, `ieee_figures.log`, `latex_audit.log`).

## One-Click Compilation (IEEE Template Selector / Overleaf / Local TeXLive)
### Option A: Official IEEE Template Selector (`template-selector.ieee.org`)
1. On **IEEE Template Selector** (`Transactions, Journals and Letters`), search **`IEEE Transactions on Network and Service Management`** (primary comms/network target) or **`IEEE Transactions on Automation Science and Engineering`** (co-primary automation/control target; stretch: **`IEEE Internet of Things Journal`**), select **Original Research** -> **LaTeX** (download `.zip` or click **Open in Overleaf**).
2. All three IEEE Transactions use the identical `\documentclass[journal]{IEEEtran}` class (`IEEEtran.cls` + `IEEEtran.bst`) already configured in `main.tex`. Copy `IEEEtran.cls` and `IEEEtran.bst` from the downloaded `.zip` into `papers/point1_ieee/` (or replace the sample `.tex` in Overleaf with `main.tex`, `references.bib`, and `figures/*.pdf`).

### Option B: Overleaf Direct Upload (Zero Local Install)
1. Upload `main.tex`, `references.bib`, and the `figures/` folder (`fig1_*.pdf` ... `fig6_*.pdf`) into a new Overleaf project (`IEEEtran.cls` and `IEEEtran.bst` are built into Overleaf).
2. Set Compiler to **pdfLaTeX** and click **Recompile**.

### Option C: Local TeXLive / MacTeX CLI
```bash
cd papers/point1_ieee
pdflatex -interaction=nonstopmode main.tex
bibtex main
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```
