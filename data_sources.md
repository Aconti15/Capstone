# County Quest — data sources, methods, and limitations

**Data build target:** 3,144 county equivalents in the 50 U.S. states and Washington, D.C. County GEOIDs are retained as five-character text strings. Puerto Rico and island areas are excluded from the assignment target.

## Data sources used by the build script

1. **PastEarth county indicators (build dated 2026-11-24)** — https://placescope.app/data/ and https://placescope.app/data/placescope-counties.csv. The source describes 3,222 rows and 148 columns, with county FIPS, names, state, representative coordinates, population, median household income, Zillow ZORI rent where available, ACS median gross rent, and climate context fields. It states that the compilation draws from Zillow Research, U.S. Census/ACS, NOAA/LOCA, EPA and FEMA. The build filters this file to the assignment's 50 states + DC FIPS list and expects 3,144 unique county GEOIDs. **Attribution:** PastEarth Research (2026). *PastEarth US county indicators, data build 2026-11-24*. https://placescope.app/data/ . The source states the compiled CSV is free to reuse with this attribution; underlying Zillow/Realtor.com data remain subject to their own research data terms.
2. **Employment outlook:** U.S. Census Bureau ACS 5-year Data Profile, DP03_0004E (civilian labor force employed estimate), 2018 and 2023. API pattern: `https://api.census.gov/data/{year}/acs/acs5/profile`. The script computes `(2023 employed estimate / 2018 employed estimate - 1) * 100`. These are two overlapping five-year ACS estimates, not a pure annual employment series; use the label and caveat in the site.
3. **Education proxy:** ACS 2023 DP02_0068PE, “Bachelor's degree or higher” among people age 25 and older. API: `https://api.census.gov/data/2023/acs/acs5/profile`. This is **not** the exact assignment's County Health Rankings measure for adults ages 25–44. It is clearly identified as a proxy in the app and audit.
4. **Culture:** U.S. Census Bureau County Business Patterns 2023, county data, NAICS 71 (Arts, Entertainment, and Recreation). Download: https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip . The script computes establishments / population * 10,000. CBP covers establishments with paid employees, so it does not count every informal or nonemployer arts activity.
5. **Rent:** Uses the latest county-level Zillow ZORI field supplied in the PastEarth build where available. Where ZORI is absent, it uses ACS median gross rent and labels that row as a fallback. The compiled file page reports its latest Zillow month as October 2026; this does **not** guarantee a September 2026 value for every county. Check `rent_source` and `rent_year` in the output.
6. **Family distance:** Calculated interactively in the app from representative county coordinates in the source data, using the Haversine great-circle formula. The visitor selects a family county; no family location is prefilled or uploaded.

## Required factor that remains incomplete

The assignment's weather factor requires the number of months whose average temperature falls within a user-selected comfort band, based on NOAA monthly county averages for 2015–2024. The online source compilation exposes climate summaries and scores, but not the twelve county-level monthly 2015–2024 averages needed to calculate that exact measure. The build therefore leaves `comfortable_months` missing. **Do not interpret missing weather as zero or treat the six-factor score as complete.** The app defaults the weather weight to zero and displays the limitation.

The education factor also remains a proxy, not the specified County Health Rankings age-25–44 measure. A complete submission should replace the education proxy and weather gap with the exact assignment datasets if the instructor requires exact definitions.

## Scoring

- Each factor is converted to a national percentile from 0–100 using only counties with observed values.
- Lower-is-better factors (rent and family distance) reverse the percentile.
- User preference sliders are normalized to weights summing to 100%.
- A county's fit score is the weighted average of available factor percentiles for that county.
- `factor_coverage` reports the share of selected weight supported by nonmissing data. Rankings with low coverage are not directly comparable to full-coverage records.
- Missing values are not imputed or invented.

## Rebuild and audit

Run `python scripts/download_all_data.py`. It writes `data/processed/county_master.csv` and `data/processed/data_audit.csv`. Review the audit before using rankings. The app also attempts this build automatically on first launch when the CSV is absent. Network access is required.
