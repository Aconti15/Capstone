# Final project status — read before submission

This package contains the complete Streamlit application code and an automated online data-build pipeline. It is a best-effort final version, but it is **not a verified, fully populated six-factor dataset at the moment this ZIP was created**.

When the app first launches with internet access, it attempts to download a 2026 county-indicator compilation and public ACS/County Business Patterns data, filter it to 3,144 county GEOIDs, and create a county master CSV plus audit.

Known limitations that must be disclosed:
- The exact NOAA 2015–2024 county-month comfort-temperature measure is not available in the source compilation, so the app leaves comfortable-month values blank and excludes weather from the default score.
- The education value is an ACS 2023 bachelor's-degree-or-higher measure for ages 25+, not the required County Health Rankings age-25–44 measure.
- Rent uses the latest Zillow ZORI field available in the source compilation where present; ACS median gross rent is a labeled fallback. It is not guaranteed to be September 2026 ZORI for every county.
- Employment growth compares two overlapping ACS 5-year estimates (2018 and 2023), rather than annual payroll employment.
- Family distance is fully calculated after a visitor selects a family county.

Before describing the ranking as complete, open the app's Methodology & data page and inspect `data/processed/data_audit.csv`. Do not claim the missing measures were collected.
