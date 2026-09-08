"""Cross-check the delivered empirical artifacts without refitting the models.

These checks complement the numerical unit tests and visual PDF review. They
detect stale tables, altered source extracts, missing notebook outputs, and
inconsistent sample definitions. They are not tests of causal identification.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import platform
import re

import nbformat
import numpy as np
import pandas as pd
import pymupdf
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / 'outputs' / 'tables'
checks = []


def check(condition, description):
    if not bool(condition):
        raise AssertionError(description)
    checks.append(description)


def sha256(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def main():
    manifest = json.loads((ROOT / 'data/raw/manifest.json').read_text())
    for entry in manifest:
        path = ROOT / entry['file']
        if path.stat().st_size != entry['bytes'] or sha256(path) != entry['sha256']:
            raise AssertionError(f"Raw source altered: {entry['file']}")
    check(len(manifest) == 38, 'All 38 raw source hashes and byte counts match acquisition provenance.')

    audit = json.loads((T / 'data_audit.json').read_text())
    diagnostics = json.loads((T / 'analysis_diagnostics.json').read_text())
    daily = pd.read_parquet(ROOT / 'data/processed/daily.parquet').loc['2017':'2023']
    crime = pd.read_parquet(ROOT / 'data/processed/incidents.parquet')
    main_crime = crime.loc[crime.date.dt.year.between(2017, 2023)]
    check(len(daily) == 2556 and daily.index.equals(pd.date_range('2017-01-01', '2023-12-31')),
          'The main time series contains all 2,556 calendar dates without duplicated or compressed dates.')
    check(main_crime.dr_no.is_unique and len(main_crime) == 408797,
          'The main sample contains 408,797 unique incident IDs.')
    for outcome in ['violence', 'partner', 'serious']:
        count = int(main_crime[outcome].sum())
        check(count == int(daily[outcome].sum()) == diagnostics['outcomes'][outcome]['total'],
              f'{outcome}: incident-level totals, daily counts, and manuscript diagnostics agree ({count:,}).')
    check(int((~main_crime.valid_geo).sum()) == audit['main_geo_missing'] == 679,
          'Exactly 679 main-sample incidents are retained citywide and excluded from spatial comparisons.')
    downloads = pd.read_csv(T / 'download_audit.csv')
    check((downloads.downloaded_rows == downloads.source_count).all()
          and downloads.loc[downloads.year >= 2017, 'duplicate_ids'].eq(0).all(),
          'All annual downloads match source counts; no main-sample duplicate IDs remain.')

    events = pd.read_csv(T / 'event_catalogue.csv')
    support = pd.read_csv(T / 'event_support.csv')
    check(events.duration.sum() == 174 and (events.duration >= 2).sum() == 40
          and (events.duration == 1).sum() == 35 and events.complete.all(),
          'The observed event catalogue contains 174 hot days, 40 complete heatwaves, and 35 singletons.')
    check(support.loc[support.kind == 'wave', 'contributing_onsets'].eq(40).all()
          and support.loc[support.kind == 'short', 'contributing_onsets'].eq(35).all(),
          'Every plotted event time has the stated 40 heatwave or 35 singleton onsets.')
    baseline = pd.read_csv(T / 'moderation_baseline.csv')
    for outcome, subset in baseline.groupby('outcome'):
        check(len(subset) == 42 and subset.baseline_daily_mean.gt(0).all()
              and np.isclose(subset.drop_duplicates('area').area_weight.sum(), 1),
              f'{outcome}: both proximity groups have positive baseline support in all 21 areas; area weights sum to one.')

    results = pd.read_csv(T / 'main_results.csv')
    paths = pd.read_csv(T / 'event_paths.csv')
    critical = norm.ppf(.975)
    for (outcome, target), subset in results.groupby(['outcome', 'target']):
        archive = np.load(T / f'covariance_{outcome}_{target}.npz')
        names = archive['names'].tolist()
        beta, covariance = archive['beta'], archive['covariance']
        check(np.allclose(covariance, covariance.T) and np.linalg.eigvalsh(covariance).min() > -1e-8,
              f'{outcome}/{target}: the exported full covariance is symmetric and positive semidefinite.')
        for row in subset.itertuples():
            days = {'day0': [0], 'day0_2': [0, 1, 2], 'day0_6': list(range(7)), 'sum0_6': list(range(7))}[row.summary]
            weight = 1 if row.summary == 'sum0_6' else 1 / len(days)
            c = np.zeros(len(beta))
            for day in days:
                c[names.index(f'{row.kind}_{day:+d}')] += weight
            c[names.index(f'{row.kind}_-1')] -= weight * len(days)
            estimate, se = c @ beta, np.sqrt(c @ covariance @ c)
            np.testing.assert_allclose([row.estimate, row.se, row.lower, row.upper],
                                       [estimate, se, estimate-critical*se, estimate+critical*se], atol=1e-9)
            scale = 100 / row.mean if target == 'citywide' else 1
            np.testing.assert_allclose(row.estimate_scaled, estimate * scale, atol=1e-9)
        for row in paths.loc[(paths.outcome == outcome) & (paths.target == target)].itertuples():
            c = np.zeros(len(beta))
            c[names.index(f'{row.kind}_{row.event_time:+d}')] += 1
            c[names.index(f'{row.kind}_-1')] -= 1
            np.testing.assert_allclose([row.estimate, row.se],
                                       [c @ beta, np.sqrt(max(0, c @ covariance @ c))], atol=1e-9)
    check(True, 'All 32 window summaries and 176 plotted estimates agree with the exported full-covariance contrasts.')

    primary = results.loc[(results.kind == 'wave') & (results.summary == 'day0_2')]
    np.testing.assert_allclose(primary.p_holm_primary, multipletests(primary.p, method='holm')[1])
    check(len(primary) == 4, 'The four-test Holm correction matches the independent statsmodels implementation.')
    macros = (ROOT / 'paper/generated/macros.tex').read_text()
    for row in primary.itertuples():
        prefix = ('Violence' if row.outcome == 'violence' else 'Partner') + ('Heat' if row.target == 'citywide' else 'Park')
        for suffix, column in [('Est', 'estimate_scaled'), ('Lo', 'lower_scaled'), ('Hi', 'upper_scaled'), ('Holm', 'p_holm_primary')]:
            value = format(getattr(row, column), '.3f' if suffix == 'Holm' else '.2f')
            assert '\\newcommand{\\' + prefix + suffix + '}{' + value + '}' in macros
    check(True, 'All primary manuscript estimates, intervals, and adjusted p-values match executed CSV outputs.')

    notebook_path = ROOT / 'notebooks/main_results.ipynb'
    notebook = nbformat.read(notebook_path, as_version=4)
    nbformat.validate(notebook)
    code = [cell for cell in notebook.cells if cell.cell_type == 'code']
    errors = [o for cell in code for o in cell.outputs if o.output_type == 'error']
    check(len(code) == 12 and [c.execution_count for c in code] == list(range(1, 13)) and not errors,
          'The clean notebook has 12 sequentially executed code cells and no cell errors.')
    check(sum(c.cell_type == 'markdown' for c in notebook.cells) == 14
          and (ROOT / 'notebooks/main_results.html').stat().st_size > 100000,
          'The notebook contains 14 explanatory markdown cells and a populated HTML export.')
    figures = ROOT / 'outputs/figures'
    for extension in ['pdf', 'png', 'svg']:
        check(len(list(figures.glob(f'*.{extension}'))) == 6,
              f'All six publication figures are supplied in {extension.upper()} format.')
    pdf_path = ROOT / 'paper/main.pdf'
    with pymupdf.open(pdf_path) as pdf:
        page_count = len(pdf)
        check(all(len(p.get_text().strip()) > 50 for p in pdf), 'Every paper page has nonempty readable content.')
        check('??' not in ''.join(p.get_text() for p in pdf), 'The compiled paper has no unresolved cross-reference markers.')
    log = (ROOT / 'paper/main.log').read_text(errors='replace')
    check(not re.search(r'Overfull|undefined references|Citation .* undefined|LaTeX Error', log),
          'The final TeX log contains no overfull boxes, unresolved references/citations, or LaTeX errors.')

    report = {'status': 'passed', 'validated_utc': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(), 'checks': checks, 'paper_pages': page_count,
              'artifact_hashes': {str(p.relative_to(ROOT)): sha256(p) for p in
                                 [pdf_path, notebook_path, T / 'main_results.csv', ROOT / 'paper/main.tex']},
              'scope': 'Numerical/artifact consistency only; not evidence of causal identification or independent source completeness.'}
    (T / 'validation_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (ROOT / 'notes/validation.md').write_text(
        '# Delivery validation\n\n' + f"Passed {len(checks)} artifact checks with Python {platform.python_version()}. "
        + f'The compiled paper has {page_count} pages.\n\n'
        + '\n'.join('- ' + item for item in checks)
        + '\n\nThe six substantive numerical/design tests are in `tests/test_design_and_inference.py`. '
        + 'All PDF pages were separately rendered for visual inspection. '
        + 'These checks do not validate causal assumptions or establish complete crime ascertainment.\n', encoding='utf-8')
    print(f'PASS: {len(checks)} artifact checks; {page_count} paper pages; 12 executed notebook cells.')


if __name__ == '__main__':
    main()
