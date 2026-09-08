# Analysis plan — recorded before outcome models were estimated

Date: 2026-09-07. This is a timestamped project plan, **not an externally registered preregistration**. Data and feasibility checks are allowed; subsequent analytical changes will be logged explicitly.

## Question and sample

Estimate the daily trajectory of police-recorded violence around recurrent extreme-heat events in the City of Los Angeles. Test whether that trajectory differs between locations near and farther from public parks. Use occurrence dates, not reporting dates. The main outcome period is 2017–2023, after the 2016 county park inventory and before the March 2024 LAPD records-system transition. Use 2015–2016 only to establish fixed baseline shares/weights for moderation.

The primary outcome is explicitly defined physical violence: homicide/manslaughter, rape, robbery, aggravated and simple assaults/batteries, and physical child abuse, as represented by the retained primary crime codes. Intimate-partner assault (codes 236 and 626) is the secondary outcome motivated by the supplied domestic-violence literature. Also report the narrower serious-violence composite excluding simple battery and child abuse. This is an analytical composite, not a claim to reproduce official UCR totals. Audit code descriptions before freezing the codebook. A primary code is counted once per distinct DR_NO.

## Heat events

Use quality-screened daily maximum temperature at NOAA Los Angeles Downtown (USW00093134). Primary threshold: **Tmax >= 32.2 °C (approximately 90 °F)**. A spell is a maximal uninterrupted run of days meeting the threshold. A heatwave is a run lasting at least two days; event time zero is the first day. A singleton is a run lasting exactly one day. Both types enter the same regression. Duration is defined retrospectively using the whole run; spell-onset estimates describe a complete trajectory, not the isolated effect of the first hot day or the marginal effect of one extra day. Never bridge missing weather observations or merge spells separated by cool days.

Estimate leads −7…−1 and lags 0…14 of *onset pulses*, jointly for singleton and spell events, on a single complete daily calendar. A day may be exposed to several event-time regressors from different onsets. Do not duplicate rows by stacking overlapping windows or use absorbing-treatment DiD estimators. All coefficients, including −1, are estimable against days outside the modeled windows under a finite-response assumption. Display contrasts relative to day −1, using the full covariance for subtraction. Test raw lead coefficients jointly against zero as well as contrasts if appropriate.

Primary summary: mean day 0–2 change relative to day −1 for heatwave onsets; secondary summaries are onset day, average day 0–6 and cumulative day 0–6, and the singleton equivalent. Report counts and percentages of the outcome mean, keeping the distinction between a sum and an average explicit.

## Seasonality and inference

Citywide OLS count model: year-by-month fixed effects, day-of-week indicators, within-month day trend, public holidays, and precipitation. The estimand is a weather-associated within-calendar-stratum change. Exact date fixed effects would absorb a common citywide exposure; this design is a recurring-event time-series analysis, not an identified staggered-adoption DiD. Conditional exogeneity of heat timing and correct seasonal/dynamic control are needed for causal interpretation.

Use Newey–West/HAC standard errors with 28 calendar-day lags, not incident-level standard errors. Show pointwise 95% intervals and a simultaneous 95% Gaussian max-|t| band for each event path, conditional on the HAC covariance. Jointly test pre-event coefficients. Holm-adjust the primary heatwave summary and moderation summary for the two substantive outcomes (four tests). Label all other specifications as sensitivity/exploratory. Do not interpret failed pretests as proof of identification or wide null intervals as equivalence.

## Park proximity moderation

Define “green zones” operationally as proximity to open-access parks in the 2016 county inventory; this does not measure tree canopy, shade, use, cooling, or a zoning policy. Compute Euclidean distance in projected meters to eligible park polygons. Main split: within 500 m versus farther than 500 m. Treat proximity as geography of recorded incidents, not residence or victim exposure. Examine 250 m / 1000 m thresholds, local parks only, and exclusion of incidents inside park polygons.

Compare *proportional deviations* near versus farther within each of the 21 LAPD areas using fixed 2015–2016 group means and common fixed area weights. Difference out same-date area shocks in these normalized units, aggregate these within-area gaps, then estimate the same event-time regression with calendar controls and HAC over dates. Negative moderation means a smaller proportional increase near parks. Report the scaling denominator and its sampling limitation; this is not a population rate and baseline weights are treated as fixed. Actual causal greening effects require variation in park provision or a stronger design: existing parks correlate with socioeconomic conditions, coastal geography, housing and policing. The moderation result is descriptive effect heterogeneity.

## Required sensitivity and diagnostics

- Alternative temperature thresholds 29.4 °C and 35 °C; minimum run length three days.
- Daily hot-day distributed-lag model to distinguish pulses from spells.
- Exclude 2020–2021; leave one year out; HAC 14/56 days; window extension.
- Poisson count-model check with matching controls and HAC if computationally feasible.
- Occurrence-date vs prompt-report restrictions (reported within seven days); coordinate completeness by year/heat; support counts and overlap frequency; station agreement with LAX/Burbank.
- A clean-window descriptive sensitivity if the number of non-overlapping events supports it; explicitly report the changed target population.

## Integrity and output

Cache exact public-data requests with retrieval dates and SHA-256 checksums; verify paginated counts and unique IDs. Keep unknown weather/coordinates missing; only fill absent crime counts to zero after validating complete daily source coverage. Generate paper tables and values directly from executed results. Deliver Python modules, a main-results notebook executed from a fresh kernel, vector and raster figures, LaTeX source, compiled PDF if tooling is available, and a concise explanation script. No simulated data are used as empirical evidence. Synthetic examples are permitted only in explicitly labeled code tests/design illustrations.
