# Write Paper Section Command

Write the following section of the paper: $ARGUMENTS

## Instructions
1. Read the CLAUDE.md for paper conventions and style guidelines
2. Read the key literature papers before writing:
   - **Acemoglu (2025)**: `literature/Institutions, Technology and Prosperity (1).pdf` — for theoretical framing (critical junctures, institutional divergence, AI parallels)
   - **Baker et al. (2025)**: `literature/2503.13323v3 (2).pdf` — for DiD methodology (parallel trends, covariates, event studies, TWFE)
3. Read the current state of results in `paper/tables/` and `paper/figures/`
4. Write the section in LaTeX in `paper/sections/`
5. Follow these writing rules:
   - Use academic "we" voice
   - Every empirical claim references a table or figure: `Table~\ref{tab:...}` or `Figure~\ref{fig:...}`
   - Every theoretical claim has a citation: `\cite{...}` or `\citep{...}`
   - Formal, precise, journal-quality prose
   - No filler sentences; every sentence must advance the argument
6. Add all new references to `paper/references.bib`
7. Make sure `paper/main.tex` includes this section via `\input{}`
8. Update `.planning/state.md`

## Section-Specific Guidelines
- **Introduction**: Hook → Gap → Contribution → Preview of results → Roadmap (1.5-2 pages)
- **Literature**: Organize thematically: (a) institutions & growth (AJR 2001, 2002, 2005; Acemoglu & Robinson 2012), (b) critical junctures & AI as disruption (Acemoglu 2025 Nobel Lecture — the core theoretical reference), (c) DiD methodology (Baker et al. 2025 — the core methodological reference, plus Roth et al. 2023)
- **Data**: Source, coverage, cleaning, summary stats table reference
- **Methodology**: Model → Identification → Assumptions → Threats
- **Results**: Walk through main table column by column, then event study
- **Robustness**: Brief motivation for each check, then results
- **Conclusion**: Findings → Implications → Limitations → Future work (1 page max)
