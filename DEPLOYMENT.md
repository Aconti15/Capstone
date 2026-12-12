# Deployment checklist

1. Install the requirements and run `python scripts/download_all_data.py` once to verify the online source downloads in your environment.
2. Review `data/processed/data_audit.csv`. Confirm 3,144 unique county GEOIDs. Check the matched/missing counts for each indicator.
3. Run `python scripts/validate_data.py`.
4. Start the app with `streamlit run app.py` and test all pages, family-county selection, and comparison.
5. Push the complete `county-compass` folder to a public GitHub repository.
6. In Streamlit Community Cloud, deploy that repository with `app.py` as the main file. The app attempts a first-launch data build if `county_master.csv` is not present. Allow time for the initial download.
7. Open the deployed URL in a private/incognito browser and verify that the data build succeeds and all pages work.

**Submission honesty check:** Do not submit the site as a complete six-factor result unless the audit confirms data coverage and the exact assignment weather and education measures have been supplied. The app currently discloses those two gaps and does not fabricate values.
