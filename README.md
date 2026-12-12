# The Great County Quest

A Streamlit county-exploration game that lets visitors set priorities, compare counties, explore county profiles, and view a weighted preference-fit score.

## Run locally

```bash
pip install -r requirements.txt
python scripts/download_all_data.py
streamlit run app.py
```

If `county_master.csv` is absent, the app attempts to download and build the dataset automatically on first launch. Internet access is required. The download may take several minutes.

## What is included

- Preference sliders and normalized weights
- Weighted percentile scoring with missing-data coverage
- County leaderboard and top-match view
- County head-to-head comparison
- County search, table, and map
- Optional family-county selection and Haversine distance calculation
- Methodology, source notes, and join audit
- Online data build script and validation script

## Important research limitations

This is a best-effort student prototype, not a fully validated six-factor ranking. It targets 3,144 counties/county equivalents in the 50 states and DC. The automated data build uses a 2026 county indicator compilation plus ACS and Census CBP data. The education variable is an ACS age-25+ bachelor's-or-higher proxy, not the required County Health Rankings age-25–44 measure. The NOAA monthly 2015–2024 comfort-month count is not calculated because the required county-month source table is not in the compilation. The app does not invent either missing measure and excludes weather from its default score. Rent may use ACS gross rent as a labeled fallback where county ZORI is absent. Read `data_sources.md` and `data/processed/data_audit.csv` before interpreting scores.

## Project files

- `app.py` — Streamlit application
- `scripts/download_all_data.py` — fetches and joins available county indicators
- `scripts/validate_data.py` — county dataset checks
- `data_sources.md` — definitions, sources, and limitations
- `DEPLOYMENT.md` — deployment checklist
