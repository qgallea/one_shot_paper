# Data Codebook: panel_final.csv

## Panel Structure
- **Unit of observation**: Country-year
- **Countries**: 161 unique
- **Years**: 2000 to 2026
- **Total observations**: 4288

## Variables

### Identifiers
| Variable | Description | Source |
|----------|-------------|--------|
| `iso3` | ISO 3166-1 alpha-3 country code | QoG |
| `country` | Country name | QoG |
| `year` | Calendar year | QoG / IMF |

### Dependent Variable
| Variable | Description | Source |
|----------|-------------|--------|
| `gdp_ppp_pc` | GDP per capita, PPP (constant 2021 int$) | WDI (2000-2024), IMF projected (2025-2026) |
| `gdp_ppp_pc_current` | GDP per capita, PPP (current int$) | WDI via QoG (2000-2024 only) |
| `log_gdp_ppp_pc` | Natural log of gdp_ppp_pc | Computed |
| `gdp_projected` | =1 if GDP is IMF-projected (2025-2026) | Computed |

### Treatment Variables
| Variable | Description | Source |
|----------|-------------|--------|
| `rol_estimate` | WGI Rule of Law estimate (annual, -2.5 to +2.5) | WGI via QoG |
| `rol_se` | WGI Rule of Law standard error | WGI via QoG |
| `rol_baseline` | Average Rule of Law 2015-2019 (time-invariant) | Computed |
| `high_rol` | =1 if rol_baseline >= median (treatment group) | Computed |
| `post2022` | =1 if year >= 2023 (post-treatment period) | Computed |
| `high_rol_post2022` | DiD interaction: high_rol x post2022 | Computed |

### Control Variables
| Variable | Description | Source |
|----------|-------------|--------|
| `trade_openness` | Trade as % of GDP | WDI via QoG |
| `human_capital` | Human Capital Index | PWT via QoG |
| `internet_pct` | Internet users (% of population) | WDI via QoG |
| `population` | Total population | WDI via QoG |
| `log_population` | Natural log of population | Computed |
| `gdp_growth` | GDP growth (annual %) | WDI via QoG |

### Auxiliary Variables
| Variable | Description | Source |
|----------|-------------|--------|
| `covid_period` | =1 if year in {2020, 2021} | Computed |
| `rel_year` | Year relative to treatment (year - 2022) | Computed |

## Notes
- Treatment assignment (high_rol) uses pre-treatment RoL only (avg 2015-2019)
- GDP for 2025-2026 is projected using IMF WEO nominal growth rates applied to 2024 WDI PPP values
- Controls and annual RoL may have missing values for 2025-2026 (data not yet released)
- Micro-states (max population < 500,000) have been dropped
- Source: QoG Standard TS (Jan 2026), IMF WEO (Feb 2026)