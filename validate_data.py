from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parents[1]
p=root/'data'/'processed'/'county_master.csv'
if not p.exists(): raise SystemExit('Missing county_master.csv. Run python scripts/download_all_data.py.')
d=pd.read_csv(p,dtype={'GEOID':str})
errors=[]
if len(d)!=3144: errors.append(f'Expected 3,144 rows; found {len(d):,}')
if 'GEOID' not in d: errors.append('Missing GEOID column')
else:
    d['GEOID']=d.GEOID.str.zfill(5)
    if d.GEOID.duplicated().any(): errors.append('Duplicate GEOIDs found')
    if not d.GEOID.str.fullmatch(r'\d{5}').all(): errors.append('GEOID must be exactly five digits')
for c in ['county_name','state_name','population','latitude','longitude']:
    if c not in d: errors.append(f'Missing base field {c}')
    elif d[c].notna().sum()==0: errors.append(f'No values in {c}')
if errors:
    print('\n'.join('ERROR: '+x for x in errors)); raise SystemExit(1)
print(f'PASS: {len(d):,} unique county GEOIDs and county geography fields.')
print('Non-missing factor coverage:')
for c in ['rent_monthly','job_growth_pct','comfortable_months','education_pct','culture_per_10k']:
    if c in d: print(f'  {c}: {d[c].notna().sum():,}/{len(d):,}')
    else: print(f'  {c}: column missing')
print('Review data_audit.csv and data_sources.md for proxy definitions and known gaps.')
