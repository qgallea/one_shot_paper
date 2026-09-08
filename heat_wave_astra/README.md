# Heatwaves, violence, and parks in Los Angeles

An empirical research package using public LAPD records, NOAA daily weather, and the 2016 Los Angeles County park inventory. **The analysis uses real downloaded observations, not simulated results.**

## Start here

- **Paper:** `paper/main.pdf`; editable LaTeX: `paper/main.tex` and `paper/references.bib`.
- **Executed walkthrough:** `notebooks/main_results.ipynb`.
- **Presentation copy:** `notebooks/main_results.html` (open in a browser).
- **Main figure:** `outputs/figures/figure_2_event_study.pdf` or `.png`.
- **90-second explanation:** section 8 of the notebook, or `notes/explain_the_paper.md`.

The notebook rebuilds processed data from the cached source extracts, estimates the main results and sensitivity models, and explains the research argument in markdown. All 12 code cells were executed in order from a fresh project kernel, without errors. It takes approximately two minutes on the development machine.

## Findings and their limits

For 2017–2023, the analysis uses **408,797 distinct recorded violence incidents**, including **101,420 intimate-partner assaults**, across **2,556 dates**. At downtown Tmax ≥32.2°C (approximately 90°F), there are **40 multi-day heatwaves**, **35 isolated hot days**, and **174 hot days**.

| Primary contrast: mean days 0–2 minus day −1 | Estimate | Pointwise 95% CI | Holm p |
|---|---:|---:|---:|
| Citywide violence, % of daily mean | +3.31% | +0.22 to +6.41% | 0.108 |
| Citywide partner assault, % of daily mean | +6.43% | +0.83 to +12.02% | 0.097 |
| Violence: near minus farther from parks | +1.72 pp | −5.47 to +8.91 pp | 1.000 |
| Partner assault: near minus farther | −3.66 pp | −16.46 to +9.15 pp | 1.000 |

Citywide point estimates suggest a short-run increase, but neither primary heat contrast rejects at 5% after the planned four-test adjustment. **Park buffering is not established; the estimates are too imprecise to imply no benefit.** Direct tests also do not establish a difference between heatwave and singleton responses.

This is an adjusted recurring-event time-series analysis. It is not a causal estimate of creating parks or a staggered-adoption DiD. Park proximity measures the locations of recorded incidents, not population risk, victim residence, tree canopy, or measured cooling. The paper and notebook explain identification assumptions, overlapping events, baseline normalization, multiplicity, and source limitations.

## Reproduce with the supplied environment (Windows PowerShell)

Run commands from the project root. The `.venv` is local to this project.

```powershell
& '.\.venv\Scripts\python.exe' -m src.data
& '.\.venv\Scripts\python.exe' -m src.analysis
& '.\.venv\Scripts\python.exe' -m src.figures
& '.\.venv\Scripts\python.exe' scripts\export_paper_tables.py
& '.\tools\tectonic.exe' -X compile paper\main.tex --outdir paper --keep-logs
```

The data and estimation commands run offline from the cached raw files. Tectonic may need an internet connection on its first use to fetch TeX packages/fonts. A portable Tectonic 0.17.0 executable and its verified release provenance are supplied in `tools/`; `pdflatex`/`latexmk` can also compile the source from the `paper` directory.

Execute the clean notebook from a fresh kernel and regenerate its HTML copy:

```powershell
& '.\.venv\Scripts\python.exe' -m ipykernel install --prefix .venv --name la-heat --display-name 'Python (LA heat study)'
& '.\.venv\Scripts\python.exe' scripts\execute_notebook.py
```

`scripts/build_notebook.py` authors the notebook and **clears its outputs**; run it only when updating the narrative, then run `execute_notebook.py` again. Do not deliver the authored-but-unexecuted intermediate as the finished notebook.

## Install on another machine

Use Python 3.12 or a compatible supported Python. The supplied environment was executed with Python 3.12.14; exact installed dependencies are in `requirements-lock.txt`.

```powershell
python -m venv .venv
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
& '.\.venv\Scripts\python.exe' -m ipykernel install --prefix .venv --name la-heat --display-name 'Python (LA heat study)'
```

On macOS/Linux use `.venv/bin/python` and an appropriate Tectonic/TeX installation; `scripts/setup_tex.py` downloads the **Windows** portable compiler only. Reinstall the local kernel after relocating the project, because its kernelspec contains the interpreter's absolute path.

## Data acquisition and provenance

`scripts/download_data.py` queries minimal public LAPD fields, paginates each year in stable ID order, checks source counts, and downloads weather and park polygons. It uses only Python's standard library. Existing files with provenance sidecars are reused. The data include no downloaded addresses or victim demographic fields.

```powershell
& '.\.venv\Scripts\python.exe' scripts\download_data.py
```

- `data/raw/manifest.json`: exact requests, timestamps, byte sizes, SHA-256 hashes.
- `data/raw/*.source.json`: individual acquisition provenance.
- `outputs/tables/download_audit.csv`: rows versus source counts and duplicate IDs.
- `outputs/tables/data_audit.json`: data-quality totals and weather coverage.
- `outputs/tables/crime_codebook.csv`: observed primary-code descriptions and outcome mapping.
- `notes/data_sources.md`: source definitions and known limitations.
- `notes/analysis_plan.md` and `notes/analysis_changes.md`: original plan and subsequent corrections. This was not an external preregistration.

The 2015 extract has incomplete area support and is retained only for audit. The 2016 extract includes 14,021 exact duplicate rows; the baseline uses its 58,240 deduplicated incidents. Main-sample 2017–2023 records have no duplicate IDs. The notebook verifies hashes and reconstructs these checks.

Refreshing source files creates a new data vintage. Re-estimate all outputs and re-assess the manuscript narrative if the data change; regenerating tables alone cannot update scientific interpretation automatically.

## Code and output map

| Path | Purpose |
|---|---|
| `src/data.py` | Source audit, NOAA parser, geometry distances, daily counts, moderation scaling |
| `src/events.py` | Maximal runs, singleton/spell pulses, missing-weather rules, event support |
| `src/inference.py` | OLS/FWL, calendar-aware HAC, covariance contrasts, simultaneous bands, Poisson and multiplier checks |
| `src/analysis.py` | Four primary models, diagnostics, sensitivity grid, leave-one-year-out results |
| `src/figures.py` | Six publication figures, each as PDF/SVG/PNG |
| `outputs/tables/main_results.csv` | Primary and additional window summaries |
| `outputs/tables/event_paths.csv` | All plotted event estimates and pointwise/simultaneous bands |
| `outputs/tables/covariance_*.npz` | Estimated coefficient vectors, full covariance matrices, and term names |
| `outputs/tables/event_catalogue.csv` | Actual event dates, durations, and intensity |
| `outputs/tables/event_support.csv` | Contributing onsets at every event time |
| `outputs/tables/sensitivity.csv` | Complete exploratory grid, including failed-support information when relevant |
| `outputs/tables/wave_minus_singleton.csv` | Direct joint-covariance comparison of event types |
| `paper/generated/` | LaTeX tables and primary values generated from executed results |

## Verification

```powershell
& '.\.venv\Scripts\python.exe' -m pytest tests -q
& '.\.venv\Scripts\python.exe' scripts\validate_outputs.py
```

Tests target substantive failure modes: run separation, lead/lag direction, repeated-event overlap, unknown-weather propagation, covariance under reference subtraction, HAC equivalence to statsmodels, and preservation of calendar gaps. Synthetic data appear **only in tests**, never as empirical observations.

The PDF was compiled and every page rendered for layout review. Figures are also supplied separately at full vector resolution; the principal event-study figure has a landscape page in the paper for readability.
