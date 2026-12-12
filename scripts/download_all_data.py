"""Build the county dataset from public sources. Run: python scripts/download_all_data.py

Network access is required. The script never fabricates missing factor values.
"""
from pathlib import Path
import io, zipfile, requests, pandas as pd, numpy as np

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
OUT = ROOT / 'data' / 'processed'
RAW.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)

COUNTY_CSV_URL = 'https://placescope.app/data/placescope-counties.csv'
ACS = 'https://api.census.gov/data/{year}/acs/acs5/profile'
CBP_ZIP = 'https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip'
TARGET_STATE_FIPS = {
 '01','02','04','05','06','08','09','10','11','12','13','15','16','17','18','19','20','21','22','23','24','25','26','27','28','29','30','31','32','33','34','35','36','37','38','39','40','41','42','44','45','46','47','48','49','50','51','53','54','55','56'
}
S = requests.Session(); S.headers.update({'User-Agent':'CountyQuest student research project/1.0'})

def fetch(url, params=None):
    r = S.get(url, params=params, timeout=180); r.raise_for_status(); return r.content

def census_profile(year, variables):
    params={'get':','.join(['NAME']+variables), 'for':'county:*', 'in':'state:*'}
    payload=requests.get(ACS.format(year=year), params=params, timeout=180)
    payload.raise_for_status(); rows=payload.json()
    d=pd.DataFrame(rows[1:],columns=rows[0])
    d['GEOID']=d['state'].str.zfill(2)+d['county'].str.zfill(3)
    d=d[d.GEOID.str[:2].isin(TARGET_STATE_FIPS)].copy()
    for c in variables: d[c]=pd.to_numeric(d[c],errors='coerce')
    return d[['GEOID']+variables]

def main():
    audit=[]
    print('Downloading compiled county source (PastEarth, build 2026-11-24)...')
    raw=fetch(COUNTY_CSV_URL); (RAW/'placescope-counties.csv').write_bytes(raw)
    base=pd.read_csv(io.BytesIO(raw),dtype={'fips':str})
    base['GEOID']=base['fips'].astype(str).str.replace(r'\.0$','',regex=True).str.zfill(5)
    base=base[base.GEOID.str[:2].isin(TARGET_STATE_FIPS)].drop_duplicates('GEOID').copy()
    if len(base)!=3144:
        raise ValueError(f'Expected 3,144 county equivalents; source filter produced {len(base):,}. No output written.')
    rename={'name':'county_name','state_name':'state_name','lat':'latitude','lon':'longitude','pop':'population','income_median':'median_income','rent_zori':'rent_zori_latest','rent_acs':'acs_median_gross_rent'}
    for old,new in rename.items():
        if old in base.columns: base=base.rename(columns={old:new})
    for c in ['latitude','longitude','population','median_income','rent_zori_latest','acs_median_gross_rent']:
        if c in base: base[c]=pd.to_numeric(base[c],errors='coerce')
    # Preserve the best available rent observation, with source explicitly recorded.
    base['rent_monthly']=base.get('rent_zori_latest',pd.Series(np.nan,index=base.index))
    base['rent_source']=np.where(base['rent_monthly'].notna(),'Zillow ZORI via PastEarth county compilation (latest available month; see source note)','')
    fallback=base['rent_monthly'].isna() & base.get('acs_median_gross_rent',pd.Series(np.nan,index=base.index)).notna()
    base.loc[fallback,'rent_monthly']=base.loc[fallback,'acs_median_gross_rent']
    base.loc[fallback,'rent_source']='ACS median gross rent fallback (not Zillow ZORI)'
    audit.append({'dataset':'PastEarth county compilation','year':2026,'target_rows':3144,'matched_rows':3144,'missing_rows':0,'status':'PASS','notes':'Used for county IDs, names, coordinates, population, income, ZORI/ACS rent and climate context. Attribution included.'})

    print('Downloading ACS 5-year employed-resident estimates for 2018 and 2023...')
    try:
        emp18=census_profile(2018,['DP03_0004E']).rename(columns={'DP03_0004E':'employed_2018'})
        emp23=census_profile(2023,['DP03_0004E']).rename(columns={'DP03_0004E':'employed_2023'})
        emp=emp18.merge(emp23,on='GEOID',how='outer',validate='one_to_one')
        emp['job_growth_pct']=np.where(emp.employed_2018>0,(emp.employed_2023/emp.employed_2018-1)*100,np.nan)
        base=base.merge(emp[['GEOID','employed_2018','employed_2023','job_growth_pct']],on='GEOID',how='left',validate='one_to_one')
        m=int(base.job_growth_pct.notna().sum())
        audit.append({'dataset':'ACS 5-year DP03 employed population','year':'2018 vs 2023','target_rows':3144,'matched_rows':m,'missing_rows':3144-m,'status':'PASS' if m>3000 else 'REVIEW','notes':'Percent change in civilian employed residents; compares two five-year ACS estimates, not annual payroll jobs.'})
    except Exception as e:
        for c in ['employed_2018','employed_2023','job_growth_pct']: base[c]=np.nan
        audit.append({'dataset':'ACS 5-year DP03 employed population','year':'2018 vs 2023','target_rows':3144,'matched_rows':0,'missing_rows':3144,'status':'FAILED','notes':str(e)[:240]})

    print('Downloading ACS education proxy (bachelor degree or higher, age 25+)...')
    try:
        edu=census_profile(2023,['DP02_0068PE']).rename(columns={'DP02_0068PE':'education_pct_25plus_proxy'})
        base=base.merge(edu,on='GEOID',how='left',validate='one_to_one')
        m=int(base.education_pct_25plus_proxy.notna().sum())
        audit.append({'dataset':'ACS DP02 education proxy','year':2023,'target_rows':3144,'matched_rows':m,'missing_rows':3144-m,'status':'PROXY','notes':'Bachelor degree or higher, population age 25+; not the assignment-specific ages 25-44 definition or County Health Rankings measure.'})
    except Exception as e:
        base['education_pct_25plus_proxy']=np.nan
        audit.append({'dataset':'ACS DP02 education proxy','year':2023,'target_rows':3144,'matched_rows':0,'missing_rows':3144,'status':'FAILED','notes':str(e)[:240]})

    print('Downloading 2023 County Business Patterns county file...')
    try:
        blob=fetch(CBP_ZIP); (RAW/'cbp23co.zip').write_bytes(blob)
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            member=next(n for n in z.namelist() if n.lower().endswith(('.csv','.txt')))
            cbp=pd.read_csv(z.open(member),dtype=str,low_memory=False)
        cbp.columns=[c.upper() for c in cbp.columns]
        naics_col='NAICS2017' if 'NAICS2017' in cbp else ('NAICS2022' if 'NAICS2022' in cbp else None)
        state_col=next((c for c in ['FIPSTATE','STATE'] if c in cbp),None)
        county_col=next((c for c in ['FIPSCTY','COUNTY'] if c in cbp),None)
        if not naics_col or not state_col or not county_col or 'ESTAB' not in cbp:
            raise ValueError('Unexpected CBP file layout: required NAICS, state, county, ESTAB columns not found.')
        arts=cbp[cbp[naics_col].astype(str).str.strip().eq('71')].copy()
        arts['GEOID']=arts[state_col].astype(str).str.zfill(2)+arts[county_col].astype(str).str.zfill(3)
        arts['establishments_arts_recreation']=pd.to_numeric(arts['ESTAB'],errors='coerce')
        arts=arts.groupby('GEOID',as_index=False)['establishments_arts_recreation'].sum()
        base=base.merge(arts,on='GEOID',how='left',validate='one_to_one')
        base['culture_per_10k']=base.establishments_arts_recreation/base.population*10000
        m=int(base.culture_per_10k.notna().sum())
        audit.append({'dataset':'2023 County Business Patterns NAICS 71','year':2023,'target_rows':3144,'matched_rows':m,'missing_rows':3144-m,'status':'PASS' if m>3000 else 'REVIEW','notes':'Arts, entertainment and recreation establishments per 10,000 residents.'})
    except Exception as e:
        base['establishments_arts_recreation']=np.nan; base['culture_per_10k']=np.nan
        audit.append({'dataset':'2023 County Business Patterns NAICS 71','year':2023,'target_rows':3144,'matched_rows':0,'missing_rows':3144,'status':'FAILED','notes':str(e)[:240]})

    # Assignment-specific monthly NOAA comfort-month count cannot be calculated from annual climate summaries.
    # Leave it missing rather than inventing a count. Keep source climate fields for context.
    base['comfortable_months']=np.nan
    base['weather_data_status']='Not calculated: requires county-level NOAA monthly 2015-2024 averages and user comfort band.'
    # Education exact age 25-44 is also not substituted silently.
    base['education_pct']=base['education_pct_25plus_proxy']
    base['education_source']='ACS 2023 bachelor degree or higher, age 25+ (proxy; not age 25-44 CHR measure)'
    base['job_source']='ACS 5-year DP03 civilian employed population: 2018 vs 2023'
    base['culture_source']='Census County Business Patterns 2023, NAICS 71'
    base['rent_year']='Latest ZORI in source compilation; ACS fallback where ZORI missing'
    # Include source climate context fields if present, but do not turn them into fake comfort-month counts.
    cols=['GEOID','county_name','state_name','latitude','longitude','population','median_income','rent_monthly','rent_source','rent_year','job_growth_pct','employed_2018','employed_2023','job_source','comfortable_months','weather_data_status','education_pct','education_pct_25plus_proxy','education_source','establishments_arts_recreation','culture_per_10k','culture_source']
    cols += [c for c in ['heat95_hist','frost_days_hist','tmax_jul_hist','precip_in_hist','score_climate'] if c in base.columns]
    out=base[[c for c in cols if c in base.columns]].copy().sort_values('GEOID')
    out.to_csv(OUT/'county_master.csv',index=False)
    pd.DataFrame(audit).to_csv(OUT/'data_audit.csv',index=False)
    print(f'Wrote {len(out):,} county records to {OUT / "county_master.csv"}')
    print(pd.DataFrame(audit).to_string(index=False))

if __name__=='__main__': main()
