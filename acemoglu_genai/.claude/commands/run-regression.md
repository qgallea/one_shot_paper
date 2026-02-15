# Run Regression Command

Run the following regression specification: $ARGUMENTS

## Instructions
1. Read the CLAUDE.md for econometric specifications and conventions
2. Create or update the appropriate numbered Jupyter notebook in `code_run/`
3. Load the final panel from `data/panel_final.csv`
4. Estimate the specified model using `statsmodels`, `linearmodels`, or `pyfixest`
5. Cluster standard errors at the country level
6. Create a publication-quality regression table:
   - Use `stargazer` or manually format LaTeX
   - Include: coefficient, SE, significance stars, N, R², number of clusters
   - Save to `paper/tables/` as `.tex`
7. Print a summary interpretation of the key coefficient(s)
8. Update `.planning/state.md` with progress

## Reminder
- The key coefficient of interest is β on (HighRoL × Post2022)
- Always report at least the baseline (no controls) and full specification (with controls)
- Check that the sample size makes sense given the panel dimensions
