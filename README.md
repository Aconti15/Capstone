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



## Project files

- `app.py` — Streamlit application
- `scripts/download_all_data.py` — fetches and joins available county indicators
- `scripts/validate_data.py` — county dataset checks
- `data_sources.md` — definitions, sources, and limitations
- `DEPLOYMENT.md` — deployment checklist
