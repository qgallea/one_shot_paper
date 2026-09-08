"""Author the explanatory notebook; execution is a separate fresh-kernel step."""
from pathlib import Path
import nbformat as nbf

ROOT=Path(__file__).resolve().parents[1]
nb=nbf.v4.new_notebook()
cells=[]

def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip()))

def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip()))

md(r"""
# Heatwaves, violence, and parks in Los Angeles

**An executed research walkthrough — 2017–2023.** This notebook reconstructs the data from the cached public extracts, executes the primary event studies, regenerates the figures, and runs the sensitivity analysis. It is also a short presentation script: each section states the question, performs the relevant analysis, and explains what the result permits us to say.

The paper's argument is: **define the heat event → estimate its temporal association with recorded violence → test whether the response differs near parks → assess uncertainty and interpretation.**

**Reading route (about 10 minutes):** read the markdown and the output of sections 2, 4, 5, 6, and 8. **Replication route:** restart the kernel and run all cells. The supplied raw snapshots make execution offline. The acquisition commands and exact source URLs are in the project README and data manifest.

This is observational research. No simulated observations enter the results. “Green zones” here means proximity to open-access parks, not measured shade, tree canopy, or a zoning policy.
""")

md("## 1. Set up the reproducible analysis")
code(r"""
from pathlib import Path
import sys, json
ROOT = Path.cwd().resolve()
if not (ROOT / 'src').exists():
    ROOT = ROOT.parent
assert (ROOT / 'src' / 'analysis.py').exists(), 'Open this notebook from the project or notebooks directory.'
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
from IPython.display import display, Markdown, Image
from src.data import prepare, moderation_series, TABLES, PROCESSED
from src.events import event_design, support_table
from src.analysis import run_primary, run_diagnostics, run_sensitivity
from src.inference import summary_contrast, contrast
from src.figures import main_figure, event_definitions, robustness_figure, park_sensitivity_figure, singleton_figure

pd.set_option('display.max_columns', 12)
pd.set_option('display.float_format', lambda x: f'{x:,.3f}')
FIGURES = ROOT / 'outputs' / 'figures'
print('Python', sys.version.split()[0], '| NumPy', np.__version__, '| pandas', pd.__version__)
""")

md(r"""
## 2. Define the data before interpreting an effect

**Question:** what is actually observed? We count distinct primary-offense records by **occurrence date**, not reporting date. “Violence” combines homicide, rape, robbery, and aggravated/simple assault, including physical child abuse; the exact codebook is exported. The nested intimate-partner outcome uses codes **236 and 626**. It measures recorded partner assaults, not all domestic abuse, true prevalence, or calls to a helpline.

LAPD changed its records system in March 2024, so the main sample ends in 2023. The 2016 park inventory predates this outcome sample. The source audit found incomplete geographic support in the 2015 extract and exact duplicate IDs in 2016. We exclude 2015 from analysis and deduplicate 2016 before using it as the fixed spatial baseline. This correction is documented in `notes/analysis_changes.md`; the plan was **not externally preregistered**.

The next cell verifies SHA-256 hashes, checks API pagination counts, screens NOAA quality flags, computes distances to open-access polygons in projected meters, and constructs full daily counts. Unknown weather and unknown coordinates are never imputed as cool days or distant locations.
""")
code(r"""
crime, daily_all, weather, data_audit = prepare()
daily = daily_all.loc['2017':'2023'].copy()
coverage = pd.read_csv(TABLES / 'annual_data_quality.csv')
display(coverage[['year','violence','partner','geocoded_percent','prompt_reporting']])
display(Markdown(
    f"We observe **{len(daily):,} days**, **{daily.violence.sum():,} violence records**, "
    f"and **{daily.partner.sum():,} partner-assault records**. "
    f"The coordinate screen excludes **{data_audit['main_geo_missing']:,}** records from spatial analysis "
    f"but retains them in citywide totals. The county inventory contains "
    f"**{data_audit['parks_open_access']:,} open-access park features**."
))
""")

md(r"""
**How to explain this:** the unit of outcome measurement is a recorded incident, while the independent exposure variation is a sequence of days. Hundreds of thousands of offenses do not mean hundreds of thousands of independent heat shocks. Source consistency checks also do not establish that all violence was reported.
""")

md(r"""
## 3. A hot day and a heatwave are different events

The primary hot-day threshold is **maximum temperature ≥32.2°C**, approximately 90°F, at NOAA Downtown/USC station USW00093134.

- A **singleton** is a maximal run of exactly one hot day.
- A **heatwave** is a maximal run of at least two consecutive hot days.
- **Day 0** is the first hot day. A cool day starts a new possible event; missing weather never joins two runs.

Classifying a heatwave uses future duration, so the estimate is a response to a *type of weather sequence*. It is not the marginal causal effect of extending an otherwise identical heatwave by one day. We also estimate a separate model where every threshold day is an exposure pulse.
""")
code(r"""
X_events, known_weather, all_spells, pulses = event_design(weather.downtown_TMAX)
events = all_spells.loc[all_spells.onset.between('2017-01-01','2023-12-31')].copy()
events['kind'] = np.where(events.duration >= 2, 'wave', 'short')
display(events.groupby('kind').agg(events=('onset','size'), hot_days=('duration','sum'),
                                 median_duration=('duration','median'), max_duration=('duration','max')))
event_definitions(weather, events)
display(Image(filename=str(FIGURES / 'figure_1_event_design.png')))
""")

md(r"""
**Read the figure carefully.** The observed temperature profile rises before the threshold is crossed. Day −1 is therefore a warm reference day. A graph normalized to that day is not a regression discontinuity, and pre-event coefficients can reflect that warming as well as confounding. Shading in the temperature panel shows the interquartile range across events; it is not an inferential confidence band.

The data also contain overlapping event windows. Rather than repeat the same crime date in several stacks, we keep one row per date and activate every applicable lead/lag pulse. This is the recurring-event construction discussed by [Miller (2023)](https://doi.org/10.1257/jep.37.2.203).
""")
code(r"""
calendar_X = X_events.loc[daily.index]
overlapping = calendar_X.sum(axis=1) > 1
outside = calendar_X.sum(axis=1) == 0
display(Markdown(f"**{overlapping.sum():,} dates** have more than one active event-time term; "
                 f"**{outside.sum():,} dates** lie outside all modeled onset windows. "
                 f"The regression still has **{len(calendar_X):,} daily rows**."))
support = support_table(weather.downtown_TMAX)
display(support.pivot(index='event_time', columns='kind', values='contributing_onsets').loc[[-7,-1,0,2,7,14]])
""")

md(r"""
## 4. Estimate the primary citywide and moderation models

For citywide counts, estimate

$$Y_t=C_t'\gamma+\sum_{k=-7}^{14}\beta_k^S S_{t-k}+\sum_{k=-7}^{14}\beta_k^W W_{t-k}+u_t.$$

Calendar controls are year×month and day-of-week indicators, a within-month linear day trend, holidays, precipitation, and a rain indicator. Exact date fixed effects would absorb the common heat exposure. This is a **recurring-event time-series model**, not a staggered-adoption DiD.

All event coefficients are estimated, including day −1. We display $\tau_k=\beta_k-\beta_{-1}$ and summarize **average days 0–2 minus day −1**. The full covariance is used when subtracting the reference. The dynamic model assumes additive responses to onsets and zero response outside the fitted window; it conditions on other observed onsets.

For moderation, near means **within 500 m of an open-access park polygon**. Within each of the 21 police areas, divide near and farther counts by their own **2016 mean**, subtract, and combine areas using common fixed baseline weights:

$$D_t=100\sum_a w_a\left(Y_{aNt}/\mu_{aN}-Y_{aFt}/\mu_{aF}\right).$$

Run the same event model on $D_t$. A negative contrast means a smaller proportional change near parks. This removes common within-area date shocks **only when those shocks are equal in the normalized units**. Income, housing, local temperature, mobility, and reporting may still differ. Baseline denominators are treated as fixed. This is neither a population risk rate nor a causal effect of adding a park.

Inference uses **28-calendar-day HAC**. The four main tests are the two outcomes × citywide/moderation, adjusted together by Holm. Figure bands control simultaneous coverage within each path, rather than across every analysis.
""")
code(r"""
# Recompute every primary coefficient and covariance from the processed observations.
fits, paths, results, pretests, moderation_daily = run_primary(crime, daily, weather)
diagnostics, events = run_diagnostics(crime, daily, weather, fits)
primary = results.loc[(results.kind == 'wave') & (results.summary == 'day0_2')].copy()
display(primary[['outcome','target','estimate_scaled','lower_scaled','upper_scaled','p','p_holm_primary']])
main_figure(paths, results, pretests)
display(Image(filename=str(FIGURES / 'figure_2_event_study.png')))
""")

code(r"""
def pick(outcome, target='citywide', kind='wave', window='day0_2'):
    return results.loc[(results.outcome==outcome) & (results.target==target) &
                       (results.kind==kind) & (results.summary==window)].iloc[0]

v, p = pick('violence'), pick('partner')
display(Markdown(f'''
### Finding 1: a positive short-run association, with qualified statistical evidence

During days 0–2, recorded violence is **{v.estimate_scaled:.2f}% higher** relative to day −1
(95% CI **{v.lower_scaled:.2f} to {v.upper_scaled:.2f}%**), or **{v.estimate:.2f} records per day**.
Partner assault is **{p.estimate_scaled:.2f}% higher** (**{p.lower_scaled:.2f} to {p.upper_scaled:.2f}%**),
or **{p.estimate:.2f} records per day**.

The nominal intervals exclude zero. However, Holm-adjusted p-values are **{v.p_holm_primary:.3f}**
and **{p.p_holm_primary:.3f}**: neither rejects at 5% within the four-test primary family.
These results support a **suggestive adjusted association**, not a demonstrated causal effect or a universally robust significance claim.

In the graph, whiskers are pointwise 95% intervals, while colored bands account for looking across the entire path.
The zero at day −1 is a normalization, not a measured effect with zero uncertainty.
'''))
""")

md("## 5. Does proximity to parks moderate the response?")
code(r"""
vpark, ppark = pick('violence','moderation'), pick('partner','moderation')
display(Markdown(f'''
### Finding 2: park buffering is not established

The near-minus-far contrast is **{vpark.estimate_scaled:+.2f} percentage points** for violence
(95% CI **{vpark.lower_scaled:.2f} to {vpark.upper_scaled:.2f}**) and
**{ppark.estimate_scaled:+.2f} percentage points** for partner assault
(**{ppark.lower_scaled:.2f} to {ppark.upper_scaled:.2f}**).

Negative values would be consistent with buffering. One point estimate is positive and the other negative;
both intervals contain meaningful reductions and increases. **An imprecise estimate is not evidence that parks do nothing.**

This compares geographic sets of offense locations within broad police areas. Park provision is not randomized,
and distance does not measure shade, park use, local cooling, or victim residence.
'''))
display(pretests.loc[(pretests.kind=='wave'), ['outcome','target','raw','df','p']])
""")

md(r"""
**Diagnostic interpretation:** `raw=False` tests six pre-event contrasts against day −1; `raw=True` tests seven raw pre-event coefficients against zero. The violence-moderation lead test is close enough to conventional cutoffs to warrant caution, not a claim of reassuringly flat pretrends. As [Roth (2022)](https://doi.org/10.1257/aeri.20210236) emphasizes, failing to reject a pretest is not evidence that identifying assumptions hold. We did not select models based on passing it.
""")

md(r"""
## 6. Can we say that spells are worse than isolated hot days?

**Question:** are the two responses different? Comparing one significant coefficient with one nonsignificant coefficient is insufficient. The correct contrast uses both coefficient vectors and their covariance from the **same joint regression**.
""")
code(r"""
comparisons = []
weights = {'wave_+0':1/3,'wave_+1':1/3,'wave_+2':1/3,'wave_-1':-1,
           'short_+0':-1/3,'short_+1':-1/3,'short_+2':-1/3,'short_-1':1}
for outcome in ['violence','partner']:
    comparisons.append({'outcome':outcome, **contrast(fits[(outcome,'citywide')],weights)})
comparison = pd.DataFrame(comparisons)
display(comparison)
singleton_figure(paths, results, pretests)
display(Image(filename=str(FIGURES / 'figure_A1_singletons.png')))
display(Markdown('**Finding 3:** the data do not establish that heatwave and singleton responses differ. '
                 'A duration dose-response is therefore not demonstrated.'))
""")

md(r"""
## 7. Change the definition, sample, and estimator

The next cell **executes** the sensitivity grid. It varies heat thresholds, minimum run length, pandemic exclusions, calendar controls, response windows, HAC bandwidths, park radii/types, police-area weights, and prompt reporting. It also estimates Poisson QMLE, a daily-threshold distributed-lag model, clean isolated windows, leave-one-year-out models, and calendar-block multiplier intervals. These are exploratory checks, not independent confirmatory discoveries.

Changes in thresholds, duration, and spatial radius change the population of events or locations being compared. The 1,000 m radius lacks a farther baseline group in one area and therefore uses 20 areas. The isolated-window analysis has only eight heatwaves, a selected subset of the main target.
""")
code(r"""
sensitivity = run_sensitivity(crime, daily, weather, fits, moderation_daily)
robustness_figure(sensitivity)
park_sensitivity_figure(sensitivity)
display(Image(filename=str(FIGURES / 'figure_3_robustness.png')))
display(Image(filename=str(FIGURES / 'figure_4_park_sensitivity.png')))
""")

md(r"""
**Finding 4:** the reported citywide point estimates remain positive, but precision weakens for some event definitions and sample restrictions. This is not evidence that longer heatwaves are more harmful: changing minimum duration changes the events, and their first-three-day point estimate is smaller here. Park moderation has no stable precisely protective pattern; the broad 1,000 m comparison is especially noisy.

The Poisson row is $100[\exp(\bar\beta_{0:2}-\beta_{-1})-1]$, a geometric mean rate-ratio contrast. OLS rows are percentages of the unconditional daily count mean. Both describe similar short-run patterns but are not identical estimands.
""")
code(r"""
# Show the day-level threshold alternative, distinct from the spell-onset model.
day_results = sensitivity.loc[sensitivity.target=='daily_hot_day',
                             ['outcome','specification','estimate','lower','upper','p']]
display(day_results)
display(pd.read_csv(TABLES / 'station_comparison.csv'))
display(Markdown('The `day0` row is the contemporaneous count coefficient for one hot-day pulse. '
                 '`sum0_6` is a sum of seven count coefficients holding other exposure pulses fixed; '
                 'it is not an estimate of the full natural heatwave burden. '
                 'Station differences show why downtown heat is only a common proxy for local exposure.'))
""")

md(r"""
## 8. Explain the paper in 90 seconds

Use the following script as a concise, rigorous account. Keep the distinction between a statistical association, a duration comparison, and a causal greening intervention.
""")
code(r"""
display(Markdown(f'''
> We study when recorded violence changes around heat events in Los Angeles and whether locations close to parks respond differently.
> We combine {int(daily.violence.sum()):,} violence records with daily weather over 2017–2023 and a 2016 park inventory.
> A hot day reaches 32.2°C; consecutive hot days form a spell. There are 40 multi-day heatwaves and 35 isolated hot days.
>
> We estimate both types jointly, with calendar controls and uncertainty calculated across dates.
> In the first three days of heatwaves, the point estimates imply {v.estimate_scaled:.1f}% more recorded violence
> and {p.estimate_scaled:.1f}% more partner assault relative to the previous day.
> Conventional intervals exclude zero, but the planned multiple-testing correction weakens that evidence.
>
> Within police areas, the near-park comparison is too imprecise to establish buffering.
> We also cannot establish that spells have a larger effect than isolated days.
> The contribution is a transparent dynamic analysis: suggestive short-run heat associations,
> with the protective role of existing parks still unresolved.
'''))
""")

md(r"""
**What to say when challenged**

| Question | Rigorous answer |
|---|---|
| Is this a causal event study? | It is a recurring-event time-series analysis. Causality requires conditional heat-timing exogeneity, adequate dynamic/seasonal controls, and stable reporting. Those are not established by the plot. |
| Are parks protective? | The confidence intervals admit protection and amplification. We cannot distinguish them precisely with these data. |
| Why not add date fixed effects? | The citywide heat exposure is common to every location on a date and would be absorbed. The moderation outcome instead compares near and farther normalized counts on the same dates within areas. |
| Why not stack every heatwave window? | Overlapping windows repeat the same outcome dates. We represent all relevant onset pulses on one daily calendar. |
| Does a longer spell cause more violence? | This sample does not establish a difference between spell and singleton responses. Duration classification is retrospective and compares different events. |
| Does a nonsignificant lead test validate the model? | No. Temperature builds before onset, lead tests can have low power, and geographic confounding remains. |
| What would strengthen the park result? | Historical canopy/shade and local weather, socioeconomic/housing measures, and a credible design using changes in green-space provision, with tests for spatial displacement. |

## 9. Sources and replication outputs

The supplied Miller paper grounds the event-study discussion. The supplied Consensus summary was used only to discover original research; it is not treated as primary evidence. Closest verified references:

- [Miller (2023), event-study choices and repeated events](https://doi.org/10.1257/jep.37.2.203).
- [Heilmann, Kahn & Tang (2021), heat, crime, and greenery in LA](https://doi.org/10.1016/j.jpubeco.2021.104408).
- [Sanz-Barbero et al. (2018), lagged intimate-partner violence indicators in Madrid](https://doi.org/10.1016/j.scitotenv.2018.06.368).
- [Dey et al. (2025), extreme heat and domestic-violence-related calls in New Orleans](https://doi.org/10.1001/jamanetworkopen.2025.30530).
- [Branas et al. (2018), a randomized vacant-land restoration intervention](https://doi.org/10.1073/pnas.1718503115).
- [Schmidheiny & Siegloch (2023), event studies and distributed lags](https://doi.org/10.1002/jae.2971).

All figures are available as PDF/SVG/PNG in `outputs/figures`. Estimates, event catalogues, support counts, audits, and covariance matrices are in `outputs/tables`. The paper source is `paper/main.tex`; its tables and primary numerical values are generated from executed results. The raw manifest is `data/raw/manifest.json`. The notebook HTML export is a convenient read-only presentation copy.
""")
code(r"""
# Final consistency checks: these inspect the actual recomputed empirical results.
assert diagnostics['n_days'] == len(daily)
assert int(daily.violence.sum()) == data_audit['main_incidents']
assert all(f.nobs == len(daily) for f in fits.values())
assert not crime.loc[crime.date.dt.year>=2017,'dr_no'].duplicated().any()
assert np.isfinite(primary[['estimate','lower','upper']].to_numpy()).all()
assert (primary.lower <= primary.estimate).all() and (primary.estimate <= primary.upper).all()
assert len(primary) == 4
display(Markdown('**Execution complete.** All four primary models and the sensitivity grid were recomputed; '
                 'data consistency and confidence-interval ordering checks passed.'))
""")

nb.cells=cells
nb.metadata={'kernelspec':{'display_name':'Python (LA heat study)','language':'python','name':'la-heat'},
             'language_info':{'name':'python','version':'3.12'},
             'title':'Heatwaves, violence, and parks in Los Angeles'}
path=ROOT/'notebooks'/'main_results.ipynb'
nbf.write(nb,path)
print('Wrote',path.name,'with',len(cells),'cells')
