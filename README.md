# One-Shot Papers

Academic papers co-authored with [Claude Code](https://claude.ai/claude-code) (Anthropic).

Each subfolder contains a complete research project — from raw data cleaning to compiled PDF — produced in a single agentic session.

## Papers

### `acemoglu_genai/`
**To What Extent Is the GenAI Revolution a Critical Juncture? Evidence from Institutional Divergence in Economic Growth**

*Quentin Gallea & Claude Code*

A difference-in-differences analysis testing whether the GenAI revolution (post-2022) has amplified economic divergence between countries with strong vs. weak institutions, as predicted by Acemoglu's critical junctures framework. The paper documents a robust null result across all specifications.

- **Data**: 161 countries, 2000–2026, WDI + IMF WEO + WGI
- **Method**: TWFE DiD with country and year fixed effects
- **Result**: No evidence of institutional divergence in GDP growth (β = −0.037, p = 0.35)
- **Output**: 30-page paper with 4 tables, 6 figures, and 7 robustness checks

### `heat_wave_astra/`
**Heatwaves, violence, and parks in Los Angeles**

*Quentin Gallea & Claude Code*

An adjusted recurring-event time-series analysis of LAPD violent-crime records, NOAA daily weather, and the 2016 LA County park inventory, testing whether heatwaves increase violence citywide and whether park proximity buffers the effect. Uses real downloaded observations, not simulated data.

- **Data**: 408,797 recorded violence incidents (2017–2023) across 2,556 dates, incl. 101,420 intimate-partner assaults; 40 multi-day heatwaves, 35 isolated hot days, 174 hot days at Tmax ≥32.2°C
- **Method**: Event-study contrasts (days 0–2 vs. day −1) with calendar-aware HAC inference, simultaneous bands, and Holm multiplicity adjustment across 4 primary tests
- **Result**: Citywide violence and partner assault rise in the days after heat onset (+3.31% and +6.43% of daily mean), but neither survives the multiplicity-adjusted 5% threshold; park-proximity buffering is not established (too imprecise, not a null result)
- **Output**: Paper, executed notebook walkthrough, 6 publication figures, and a full data-provenance/verification suite (raw source downloads excluded from this repo; regenerable via `scripts/download_data.py`)
