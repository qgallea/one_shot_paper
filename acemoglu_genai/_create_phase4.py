"""Create Phase 4 robustness notebook."""
import nbformat as nbf

def make_cell(lines):
    return nbf.v4.new_code_cell("\n".join(lines))

nb = nbf.v4.new_notebook()
nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
cells = []

cells.append(nbf.v4.new_markdown_cell(
    "# 06 — Robustness Checks\n\n"
    "**Purpose**: Stress-test the main DiD findings with alternative specifications.\n\n"
    "**Checks**:\n"
    "1. Placebo tests (fake treatment at 2015, 2018)\n"
    "2. Alternative treatment: RoL terciles\n"
    "3. Continuous treatment (RoL interacted with Post)\n"
    "4. Drop OPEC / commodity-dependent countries\n"
    "5. Exclude COVID period (2020-2021)\n"
    "6. Restrict to observed GDP only (drop 2025-2026 IMF projections)\n\n"
    "**Output**: `paper/tables/tab_robustness.tex`"
))

cells.append(make_cell([
    "import pandas as pd",
    "import numpy as np",
    "from linearmodels.panel import PanelOLS",
    "import warnings",
    'warnings.filterwarnings("ignore")',
    "",
    "np.random.seed(42)",
    "",
    'panel = pd.read_csv("../data/panel_final.csv")',
    'print(f"Panel: {panel.shape}")',
    "",
    "# Store all robustness results",
    "rob_results = {}",
    "",
    "def run_did(df, dep='log_gdp_ppp_pc', treat='high_rol_post2022', label=''):",
    '    """Run baseline TWFE DiD and return key stats."""',
    '    pdata = df.set_index(["iso3", "year"])',
    "    mod = PanelOLS(",
    "        dependent=pdata[dep],",
    "        exog=pdata[[treat]],",
    "        entity_effects=True,",
    "        time_effects=True,",
    "    )",
    '    res = mod.fit(cov_type="clustered", cluster_entity=True)',
    "    coef = res.params[treat]",
    "    se = res.std_errors[treat]",
    "    pval = res.pvalues[treat]",
    "    n = res.nobs",
    "    n_cl = res.entity_info.total",
    "    stars = '***' if pval < 0.01 else '**' if pval < 0.05 else '*' if pval < 0.10 else ''",
    '    print(f"{label:<45} beta={coef:>8.4f}{stars:<3}  SE={se:.4f}  p={pval:.4f}  N={n:>5}  clusters={n_cl}")',
    "    return {'label': label, 'coef': coef, 'se': se, 'pval': pval, 'n': n, 'clusters': n_cl, 'stars': stars}",
]))

# Main baseline for reference
cells.append(make_cell([
    "# === 0. MAIN BASELINE (for reference) ===",
    'rob_results["baseline"] = run_did(panel, label="(0) Main baseline")',
]))

# Placebo tests
cells.append(make_cell([
    "# === 1. PLACEBO TESTS: Fake treatment dates ===",
    "# Use only pre-treatment data (before 2023)",
    'pre = panel[panel["year"] <= 2022].copy()',
    "",
    "# Placebo 1: fake treatment at 2015",
    'pre["post2014_fake"] = (pre["year"] >= 2015).astype(int)',
    'pre["high_rol_post2014_fake"] = pre["high_rol"] * pre["post2014_fake"]',
    'rob_results["placebo_2015"] = run_did(pre, treat="high_rol_post2014_fake",',
    '    label="(1a) Placebo: fake treatment 2015")',
    "",
    "# Placebo 2: fake treatment at 2018",
    'pre["post2017_fake"] = (pre["year"] >= 2018).astype(int)',
    'pre["high_rol_post2017_fake"] = pre["high_rol"] * pre["post2017_fake"]',
    'rob_results["placebo_2018"] = run_did(pre, treat="high_rol_post2017_fake",',
    '    label="(1b) Placebo: fake treatment 2018")',
]))

# Alternative treatment: terciles
cells.append(make_cell([
    "# === 2. ALTERNATIVE TREATMENT: RoL terciles ===",
    "# Top tercile vs bottom tercile (drop middle)",
    'tercile_cuts = panel["rol_baseline"].quantile([1/3, 2/3])',
    'print(f"Tercile cutoffs: {tercile_cuts.values}")',
    "",
    'panel["rol_tercile"] = pd.cut(panel["rol_baseline"],',
    "    bins=[-np.inf, tercile_cuts.iloc[0], tercile_cuts.iloc[1], np.inf],",
    '    labels=["Low", "Mid", "High"])',
    "",
    "# Drop middle tercile",
    'panel_t13 = panel[panel["rol_tercile"] != "Mid"].copy()',
    'panel_t13["high_rol_t3"] = (panel_t13["rol_tercile"] == "High").astype(int)',
    'panel_t13["high_rol_t3_post"] = panel_t13["high_rol_t3"] * panel_t13["post2022"]',
    "",
    'n_high = panel_t13[panel_t13["high_rol_t3"]==1]["iso3"].nunique()',
    'n_low = panel_t13[panel_t13["high_rol_t3"]==0]["iso3"].nunique()',
    'print(f"Top tercile: {n_high} countries, Bottom tercile: {n_low} countries")',
    "",
    'rob_results["tercile"] = run_did(panel_t13, treat="high_rol_t3_post",',
    '    label="(2) Top vs bottom RoL tercile")',
]))

# Continuous treatment
cells.append(make_cell([
    "# === 3. CONTINUOUS TREATMENT: RoL x Post ===",
    'panel["rol_cont_post"] = panel["rol_baseline"] * panel["post2022"]',
    'rob_results["continuous"] = run_did(panel, treat="rol_cont_post",',
    '    label="(3) Continuous RoL x Post2022")',
]))

# Drop OPEC / commodity countries
cells.append(make_cell([
    "# === 4. DROP OPEC / COMMODITY-DEPENDENT COUNTRIES ===",
    "# OPEC members + major commodity exporters",
    "opec_iso3 = [",
    '    "DZA", "AGO", "COG", "GNQ", "GAB", "IRN", "IRQ", "KWT",',
    '    "LBY", "NGA", "SAU", "ARE", "VEN", "ECU",  # OPEC',
    '    "RUS", "NOR", "KAZ", "TKM", "AZE", "BRN",  # Major oil/gas',
    "]",
    'panel_nopec = panel[~panel["iso3"].isin(opec_iso3)].copy()',
    'n_dropped = panel["iso3"].nunique() - panel_nopec["iso3"].nunique()',
    'print(f"Dropped {n_dropped} OPEC/commodity countries")',
    "",
    'rob_results["no_opec"] = run_did(panel_nopec,',
    '    label="(4) Drop OPEC/commodity countries")',
]))

# Exclude COVID
cells.append(make_cell([
    "# === 5. EXCLUDE COVID PERIOD (2020-2021) ===",
    'panel_nocovid = panel[~panel["year"].isin([2020, 2021])].copy()',
    'print(f"Sample without COVID years: {len(panel_nocovid)} obs")',
    "",
    'rob_results["no_covid"] = run_did(panel_nocovid,',
    '    label="(5) Exclude 2020-2021 (COVID)")',
]))

# Restrict to observed GDP only
cells.append(make_cell([
    "# === 6. RESTRICT TO OBSERVED GDP (drop 2025-2026 projections) ===",
    'panel_obs = panel[panel["gdp_projected"] == 0].copy()',
    'print(f"Observed GDP only (2000-2024): {len(panel_obs)} obs")',
    "",
    'rob_results["observed_only"] = run_did(panel_obs,',
    '    label="(6) Observed GDP only (2000-2024)")',
]))

# Summary table
cells.append(make_cell([
    "# === SUMMARY OF ALL ROBUSTNESS CHECKS ===",
    "print()",
    'print("=" * 90)',
    'print("ROBUSTNESS SUMMARY")',
    'print("=" * 90)',
    'print(f"{"Check":<45} {"beta":>8} {"SE":>8} {"p":>8} {"N":>6} {"Cl":>5}")',
    'print("-" * 90)',
    "for key, r in rob_results.items():",
    '    print(f"{r[\"label\"]:<45} {r[\"coef\"]:>8.4f}{r[\"stars\"]:<3} {r[\"se\"]:>8.4f} {r[\"pval\"]:>8.4f} {r[\"n\"]:>6} {r[\"clusters\"]:>5}")',
]))

# Generate LaTeX robustness table
cells.append(make_cell([
    "# === Generate LaTeX robustness table ===",
    "lines = []",
    'lines.append(r"\\begin{table}[htbp]")',
    'lines.append(r"\\centering")',
    'lines.append(r"\\caption{Robustness Checks}")',
    'lines.append(r"\\label{tab:robustness}")',
    'lines.append(r"\\begin{tabular}{lccccc}")',
    'lines.append(r"\\toprule")',
    'lines.append(r"Specification & $\\hat{\\beta}$ & Std. Err. & $p$-value & $N$ & Clusters \\\\")',
    'lines.append(r"\\midrule")',
    "",
    "# Row labels for LaTeX",
    "latex_labels = {",
    '    "baseline": "Main baseline (Table \\\\ref{tab:main_results}, col.~1)",',
    '    "placebo_2015": "Placebo: fake treatment at 2015",',
    '    "placebo_2018": "Placebo: fake treatment at 2018",',
    '    "tercile": "Top vs.\\\\ bottom RoL tercile",',
    '    "continuous": "Continuous RoL $\\\\times$ Post2022",',
    '    "no_opec": "Drop OPEC/commodity countries",',
    '    "no_covid": "Exclude 2020--2021 (COVID)",',
    '    "observed_only": "Observed GDP only (2000--2024)",',
    "}",
    "",
    "for key, r in rob_results.items():",
    "    label = latex_labels.get(key, r['label'])",
    "    stars = r['stars']",
    '    lines.append(',
    '        f"{label} & {r[\"coef\"]:.4f}{stars} & ({r[\"se\"]:.4f}) "',
    '        f"& {r[\"pval\"]:.3f} & {r[\"n\"]:,} & {r[\"clusters\"]} \\\\\\\\"',
    "    )",
    "    if key == 'baseline':",
    '        lines.append(r"\\midrule")',
    "",
    'lines.append(r"\\bottomrule")',
    'lines.append(r"\\end{tabular}")',
    'lines.append(r"\\begin{tablenotes}")',
    'lines.append(r"\\small")',
    'lines.append(r"\\item \\textit{Notes:} All specifications include country and year fixed effects. "',
    'r"Standard errors clustered at country level. "',
    'r"$^{***}p<0.01$, $^{**}p<0.05$, $^{*}p<0.10$.")',
    'lines.append(r"\\end{tablenotes}")',
    'lines.append(r"\\end{table}")',
    "",
    'latex_text = chr(10).join(lines)',
    'with open("../paper/tables/tab_robustness.tex", "w") as f:',
    "    f.write(latex_text)",
    'print("Saved to paper/tables/tab_robustness.tex")',
    "print()",
    "print(latex_text)",
]))

nb.cells = cells
nbf.write(nb, "code_run/06_robustness.ipynb")
print("Created 06_robustness.ipynb")
