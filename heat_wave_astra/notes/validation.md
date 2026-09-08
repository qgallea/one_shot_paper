# Delivery validation

Passed 27 artifact checks with Python 3.12.14. The compiled paper has 17 pages.

- All 38 raw source hashes and byte counts match acquisition provenance.
- The main time series contains all 2,556 calendar dates without duplicated or compressed dates.
- The main sample contains 408,797 unique incident IDs.
- violence: incident-level totals, daily counts, and manuscript diagnostics agree (408,797).
- partner: incident-level totals, daily counts, and manuscript diagnostics agree (101,420).
- serious: incident-level totals, daily counts, and manuscript diagnostics agree (183,389).
- Exactly 679 main-sample incidents are retained citywide and excluded from spatial comparisons.
- All annual downloads match source counts; no main-sample duplicate IDs remain.
- The observed event catalogue contains 174 hot days, 40 complete heatwaves, and 35 singletons.
- Every plotted event time has the stated 40 heatwave or 35 singleton onsets.
- partner: both proximity groups have positive baseline support in all 21 areas; area weights sum to one.
- violence: both proximity groups have positive baseline support in all 21 areas; area weights sum to one.
- partner/citywide: the exported full covariance is symmetric and positive semidefinite.
- partner/moderation: the exported full covariance is symmetric and positive semidefinite.
- violence/citywide: the exported full covariance is symmetric and positive semidefinite.
- violence/moderation: the exported full covariance is symmetric and positive semidefinite.
- All 32 window summaries and 176 plotted estimates agree with the exported full-covariance contrasts.
- The four-test Holm correction matches the independent statsmodels implementation.
- All primary manuscript estimates, intervals, and adjusted p-values match executed CSV outputs.
- The clean notebook has 12 sequentially executed code cells and no cell errors.
- The notebook contains 14 explanatory markdown cells and a populated HTML export.
- All six publication figures are supplied in PDF format.
- All six publication figures are supplied in PNG format.
- All six publication figures are supplied in SVG format.
- Every paper page has nonempty readable content.
- The compiled paper has no unresolved cross-reference markers.
- The final TeX log contains no overfull boxes, unresolved references/citations, or LaTeX errors.

The six substantive numerical/design tests are in `tests/test_design_and_inference.py`. All PDF pages were separately rendered for visual inspection. These checks do not validate causal assumptions or establish complete crime ascertainment.
