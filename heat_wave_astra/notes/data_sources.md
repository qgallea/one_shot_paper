# Public data sources and measurement decisions

Retrieved 2026-09-07. Exact query URLs, file sizes, and SHA-256 hashes are in `data/raw/manifest.json`. Raw sources are retained, including excluded observations needed for audit.

## LAPD records

- [Crime Data from 2010 to 2019](https://data.lacity.org/Public-Safety/Crime-Data-from-2010-to-2019/63jg-8b9z), API dataset `63jg-8b9z`.
- [Crime Data from 2020 to 2024](https://data.lacity.org/Public-Safety/Crime-Data-from-2020-to-2024/2nrs-mtv8), API dataset `2nrs-mtv8`.

The downloaded metadata note a new records system adopted March 7, 2024 and that the historical legacy extracts no longer receive new information. No 2024–2026 offense records are used. These are City of Los Angeles LAPD records, not a countywide measure.

Fields: incident ID, occurrence/report date, police area, reporting district, primary code/description, Part 1/2 flag, premise code, latitude, longitude. Addresses, names and victim demographic fields are not requested. Primary codes 110, 113, 121, 122, 210, 220, 230, 231, 235, 236, 250, 251, 622, 623, 624, 625, 626, 627 define the primary composite. Code 113 is negligent manslaughter and contributes 13 main-sample records. Partner assault is codes 236/626; a narrower serious composite is exported. These are research definitions and do not reproduce all official UCR counting rules.

API crime codes are text fields, so query literals are quoted. Pagination uses DR_NO ordering and source `count(*)` verification. Exact duplicate IDs are removed only if all retrieved fields agree. Conflicting duplicates would raise an error. No duplicate IDs occur in the 2017–2023 sample.

**Coverage anomaly:** 2015 has zero selected records in areas 19 and 21, two in area 20, and very few in area 18; it is excluded from analysis. The 2016 source has 72,261 rows and 14,021 exact duplicates; its 58,240 unique records form the baseline. This discrepancy is a property of the retrieved source snapshot, not a reason to invent or reallocate incidents.

**Spatial screen:** retain latitudes 33.65–34.40 and longitudes −118.70 to −118.15. This excludes missing, zero, and implausible coordinates but is not a polygon-based validation of every point. Of 408,797 main records, 679 fail; they remain in citywide counts. Public positions are approximate and not residences. Positive daily counts and hash consistency do not verify complete reporting of violence.

## NOAA GHCN-Daily

- [Station-specific `.dly` files](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/).
- [GHCN-Daily fixed-width format and quality flags](https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt).
- [Downtown/USC station record for July 2018](https://www.ncdc.noaa.gov/monitoring-content/sotc/global/2018/jul/losAngelesDowntown-201807.pdf), supporting the map coordinate 34.0236, −118.2911. Current catalogue metadata are not used to infer historical station movement.

Stations: Downtown/USC `USW00093134` (primary), LAX `USW00023174`, Burbank `USW00023152`. Temperature values are tenths of Celsius; precipitation tenths of millimeters. Values −9999 and any observation carrying a nonblank quality flag are missing. Published trace precipitation remains numeric zero. All downtown main-sample weather variables are complete. There is no imputation for missing LAX/Burbank temperature.

The heat rule is **Tmax ≥32.2°C**, chosen as an absolute approximately 90°F threshold. It is not a local percentile, heat index, UTCI, or official heat alert. Warm-season percentile definitions and measured local thermal exposure would answer related but different questions.

## Parks

- [2016 county needs-assessment report](https://lacountyparkneeds.org/final-report/).
- [Official county Park Needs Assessment GIS service](https://public.gis.lacounty.gov/arcgis/rest/services/PARKS/Park_Needs_Assessment/MapServer).
- [Parks and Open Space, layer 35](https://public.gis.lacounty.gov/arcgis/rest/services/PARKS/Park_Needs_Assessment/MapServer/35).

The service identifies data developed for the historical county assessment. Downloaded total: 3,035 features; 2,405 are labeled Open Access. Other access types are excluded. Natural areas and regional open spaces are included in the primary park measure; local-park-only estimates are a sensitivity.

The retrieved service is a fixed historical-inventory proxy, not an immutable 2016 time machine or a park-opening history. We cannot establish all past edits or the evolution of shade/canopy since the assessment. Polygons are repaired for validity and projected to EPSG:26911 (NAD83 / UTM 11N). Distances are to the polygon, so points inside have zero distance. The park-interior exclusion uses a 1 m numerical tolerance.

The moderator compares crime counts in fixed near/far geographic sets with common 2016 area weights. Its scale is proportional to baseline recorded counts, not population. Baseline uncertainty is not propagated, and socioeconomic differences are not eliminated. Only the 1000 m spatial sensitivity loses one area because the farther baseline denominator is zero.
