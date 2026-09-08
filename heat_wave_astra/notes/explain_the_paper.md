# Explain the paper in 90 seconds

We study how recorded violence changes around heat events in Los Angeles, and whether locations close to parks respond differently. We combine 408,797 violence records—including 101,420 intimate-partner assaults—with daily weather over 2017–2023 and a 2016 park inventory.

An event can be an isolated hot day or a run of consecutive hot days. At the primary threshold of 32.2°C, we observe 40 multi-day heatwaves and 35 isolated hot days. We estimate their trajectories jointly, keeping one observation per date so overlapping windows do not duplicate the evidence.

During the first three days of a heatwave, the point estimates imply 3.3% more recorded violence and 6.4% more partner assault relative to the day before onset. Conventional 95% intervals exclude zero, but correction for the four main tests weakens that evidence. The findings are suggestive adjusted associations.

Within police areas, the near-park comparison is too imprecise to establish buffering. We also cannot establish that heatwaves and isolated hot days have different effects. Park proximity is not randomized and does not measure actual cooling.

The contribution is a transparent dynamic analysis: positive short-run heat associations, with the protective role of existing parks still unresolved.

## Three figures to use

1. **What counts as an event?** `outputs/figures/figure_1_event_design.png` explains maximal runs, onset, and the warming that occurs before day zero.
2. **Main event study.** `outputs/figures/figure_2_event_study.png` shows citywide responses and the near-minus-far contrasts, with both pointwise and simultaneous uncertainty.
3. **Robustness.** `outputs/figures/figure_3_robustness.png` shows that positive point estimates are not the same as stable statistical significance.

## Language to preserve

- Say **recorded violence**, not all violence or true prevalence.
- Say **association** unless explicitly stating the assumptions required for causality.
- Say **park moderation is unresolved**, not that parks do not work.
- Say **the duration responses are not distinguishable here**, not that multi-day heatwaves are proven worse.
- Say **40 heatwaves**, not hundreds of thousands of independent heat exposures.
