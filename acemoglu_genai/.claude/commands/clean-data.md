# Clean Dataset Command

Clean and prepare the raw dataset: $ARGUMENTS

## Instructions
1. Read the CLAUDE.md for project conventions
2. Create a new numbered Jupyter notebook in `code_build/`
3. Start with a markdown cell describing: purpose, input file(s), output file(s), source of data
4. Load the raw data from `raw_data/`
5. Perform cleaning steps:
   - Standardize country names/codes (use ISO 3166-1 alpha-3)
   - Handle missing values (document strategy)
   - Ensure consistent year coverage
   - Rename columns to snake_case
   - Document any observations dropped and why
6. Save the cleaned output to `data/` as CSV
7. Print a summary: shape, columns, missing values, date range, number of unique countries
8. Update `.planning/state.md` with progress

## Quality Checks
- No duplicate country-year pairs
- Country codes match across datasets
- All numeric columns are actually numeric (no hidden strings)
