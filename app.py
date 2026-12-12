from pathlib import Path
import subprocess, sys, math
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

st.set_page_config(page_title='The Great County Quest', page_icon='🧭', layout='wide')
ROOT=Path(__file__).parent; DATA=ROOT/'data'/'processed'/'county_master.csv'; AUDIT=ROOT/'data'/'processed'/'data_audit.csv'
st.markdown('''<style>
.stApp{background:linear-gradient(135deg,#f5f8fc 0%,#eef3f9 100%)}.block-container{padding-top:1.5rem;max-width:1450px}
.hero{padding:2rem 2.2rem;border-radius:22px;background:linear-gradient(115deg,#10243e,#1c4c72);color:white;margin-bottom:1rem}
.hero h1{color:white;font-size:2.5rem;margin:0}.hero p{color:#dce9f5;font-size:1.05rem;margin:.5rem 0 0}
</style>''',unsafe_allow_html=True)
FACTORS={
 'rent_monthly':('Monthly rent','Lower is better',False,'USD/month'),
 'job_growth_pct':('Job outlook','Higher is better',True,'% change in employed residents, 2018–2023'),
 'comfortable_months':('Comfortable weather','More is better',True,'months (NOAA 2015–2024; currently unavailable)'),
 'education_pct':('Education','Higher is better',True,'% with bachelor degree or higher, age 25+ proxy'),
 'culture_per_10k':('Arts & recreation','Higher is better',True,'establishments per 10,000 residents'),
 'family_distance_miles':('Family distance','Lower is better',False,'straight-line miles')}

def load():
    if not DATA.exists(): return pd.DataFrame()
    d=pd.read_csv(DATA,dtype={'GEOID':str}); d['GEOID']=d.GEOID.str.zfill(5)
    for c in FACTORS:
        if c in d: d[c]=pd.to_numeric(d[c],errors='coerce')
    return d

def pct_score(s,high):
    x=pd.to_numeric(s,errors='coerce'); n=x.notna().sum()
    if n<2:return pd.Series(np.nan,index=s.index)
    p=x.rank(pct=True)*100
    return p if high else 100-p

def score(d,w):
    x=d.copy(); cols=[]; ww={}
    for c,v in w.items():
        if c in x and v>0:
            sc='score_'+c; x[sc]=pct_score(x[c],FACTORS[c][2])
            if x[sc].notna().any(): cols.append(sc); ww[sc]=v
    if not cols: x['fit_score']=np.nan; x['factor_coverage']=0; return x
    numerator=sum(x[c].fillna(0)*ww[c] for c in cols)
    denominator=sum(x[c].notna()*ww[c] for c in cols)
    x['fit_score']=(numerator/denominator.replace(0,np.nan)).round(1)
    x['factor_coverage']=(denominator/sum(ww.values())*100).round(0)
    return x

def haversine(lat1,lon1,lat2,lon2):
    r=3958.7613
    p1=np.radians(lat1); p2=np.radians(lat2)
    dp=np.radians(lat2-lat1); dl=np.radians(lon2-lon1)
    a=np.sin(dp/2)**2+np.cos(p1)*np.cos(p2)*np.sin(dl/2)**2
    return 2*r*np.arcsin(np.sqrt(a))

st.markdown('''<div class="hero"><div style="font-size:2.6rem">🧭</div><h1>THE GREAT COUNTY QUEST</h1><p>Play the trade-offs. Explore the map. Find a place that fits your next chapter.</p></div>''',unsafe_allow_html=True)
df=load()
if df.empty:
    st.warning('The county dataset is not bundled as fabricated sample data. The app is configured to build it from online sources on first launch.')
    if not st.session_state.get('county_download_attempted', False):
        st.session_state['county_download_attempted'] = True
        with st.spinner('First launch: downloading county geography and available public indicators. This may take a few minutes...'):
            try:
                result=subprocess.run([sys.executable,str(ROOT/'scripts'/'download_all_data.py')],capture_output=True,text=True,timeout=900)
                if result.returncode==0:
                    st.success('County dataset created. Refreshing the app...')
                    st.cache_data.clear(); st.rerun()
                else:
                    st.error('Automatic data download did not complete. Use the retry button below and review the error details.')
                    st.code((result.stderr or result.stdout)[-5000:])
            except Exception as exc:
                st.error(f'Automatic download could not run: {exc}')
    if st.button('Retry county data download',type='primary'):
        st.session_state['county_download_attempted']=False
        st.rerun()
    st.info('If running locally, you can also run `python scripts/download_all_data.py` from the project folder. The exact NOAA comfort-month and age-25–44 education measures remain disclosed as gaps; no values are invented.')
    st.stop()

st.caption(f"County records loaded: {len(df):,}. Target: 3,144 county equivalents in the 50 states + Washington, D.C.")
if len(df)!=3144: st.error(f'County coverage is {len(df):,}, not the required 3,144. Check the audit before relying on rankings.')
with st.sidebar:
    st.header('🎮 Quest controls')
    page=st.radio('Choose your quest',['Build my lifestyle','County leaderboard','Head-to-head','Explore counties','Methodology & data'])
    st.divider(); st.caption('Missing observations are not invented. Every score shows factor coverage.')

# Family county is a user setting; no personal family location is collected or prefilled.
if page in ['Build my lifestyle','County leaderboard','Head-to-head']:
    labels=df.county_name.astype(str)+', '+df.state_name.astype(str)+' ('+df.GEOID+')'
    choice_map=dict(zip(labels,df.index))
    family_label=st.sidebar.selectbox('Family county (optional)', ['Not selected']+list(labels),index=0)
    work=df.copy()
    if family_label!='Not selected' and {'latitude','longitude'}.issubset(work.columns):
        fam=work.loc[choice_map[family_label]]
        if pd.notna(fam.get('latitude')) and pd.notna(fam.get('longitude')):
            work['family_distance_miles']=haversine(work.latitude,work.longitude,float(fam.latitude),float(fam.longitude))

if page=='Build my lifestyle':
    st.subheader('Round 1 · Choose what matters')
    st.write('Set your priorities. The weights are normalized automatically. Weather and family distance are optional until their inputs are available.')
    defaults={'rent_monthly':4,'job_growth_pct':4,'comfortable_months':0,'education_pct':3,'culture_per_10k':2,'family_distance_miles':2}
    priorities={}; cols=st.columns(2)
    for i,(k,(label,direction,_,unit)) in enumerate(FACTORS.items()):
        with cols[i%2]:
            maxv=5; default=defaults[k]
            priorities[k]=st.slider(label,0,maxv,default,key='weight_'+k,help=direction)
            st.caption(direction+' · '+unit)
    total=sum(priorities.values())
    if total==0: st.warning('Choose at least one factor.'); st.stop()
    weights={k:v/total for k,v in priorities.items()}
    st.subheader('Your preference mix')
    st.bar_chart(pd.DataFrame({'Weight (%)':{FACTORS[k][0]:round(v*100,1) for k,v in weights.items()}}))
    ranked=score(work,weights).dropna(subset=['fit_score']).sort_values('fit_score',ascending=False)
    st.subheader('🏆 Your leading matches')
    if ranked.empty: st.info('No selected factors have data coverage yet.')
    else:
        cols=[c for c in ['county_name','state_name','fit_score','factor_coverage','population','median_income','rent_monthly','job_growth_pct','comfortable_months','education_pct','culture_per_10k','family_distance_miles'] if c in ranked]
        st.dataframe(ranked[cols].head(15),use_container_width=True,hide_index=True)
        top=ranked.iloc[0]
        st.success(f"Current top match: {top.county_name}, {top.state_name} — {top.fit_score:.1f}/100, with {top.factor_coverage:.0f}% of selected weight supported by data.")
        st.caption('A score is a preference-fit comparison, not a guarantee or a recommendation to move.')

elif page=='County leaderboard':
    st.subheader('🏆 County leaderboard')
    weights={k:1 for k in FACTORS}
    if family_label=='Not selected': weights['family_distance_miles']=0
    weights['comfortable_months']=0
    ranked=score(work,weights).dropna(subset=['fit_score']).sort_values('fit_score',ascending=False)
    minimum=st.slider('Minimum factor coverage (%)',0,100,50)
    ranked=ranked[ranked.factor_coverage>=minimum]
    st.dataframe(ranked[[c for c in ['county_name','state_name','fit_score','factor_coverage','rent_monthly','job_growth_pct','education_pct','culture_per_10k'] if c in ranked]].head(100),use_container_width=True,hide_index=True)
    if len(ranked): st.plotly_chart(px.bar(ranked.head(15),x='fit_score',y='county_name',color='state_name',orientation='h',title='Top 15 counties by available-factor score'),use_container_width=True)

elif page=='Head-to-head':
    st.subheader('⚔️ County face-off')
    opts=list(choice_map)
    a=st.selectbox('County A',opts,index=0); b=st.selectbox('County B',opts,index=min(1,len(opts)-1))
    ra=work.loc[choice_map[a]]; rb=work.loc[choice_map[b]]
    rows=[]
    for c,(label,direction,_,unit) in FACTORS.items():
        rows.append({'Measure':label,'County A':ra.get(c,np.nan),'County B':rb.get(c,np.nan),'Direction':direction,'Unit':unit})
    st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    st.caption('The comparison displays raw values; direction indicates which way is preferred.')

elif page=='Explore counties':
    st.subheader('🗺️ Explore all counties')
    q=st.text_input('Search county or state')
    view=df.copy()
    if q: view=view[view.county_name.astype(str).str.contains(q,case=False,na=False)|view.state_name.astype(str).str.contains(q,case=False,na=False)]
    st.dataframe(view[[c for c in ['county_name','state_name','GEOID','population','median_income','rent_monthly','job_growth_pct','education_pct','culture_per_10k'] if c in view]].head(1000),use_container_width=True,hide_index=True)
    if {'latitude','longitude'}.issubset(view.columns):
        st.map(view.dropna(subset=['latitude','longitude']).rename(columns={'latitude':'lat','longitude':'lon'}),latitude='lat',longitude='lon')

else:
    st.subheader('📚 Methodology & data sources')
    st.markdown('''**Scoring.** Each available factor is converted to a percentile from 0–100. Higher-is-better factors retain the percentile; lower-is-better factors reverse it. User weights are normalized and averaged over the factors with data for each county. The coverage percentage reveals how much of the selected weight is supported.

**Important limitations.** This is a best-effort research prototype. It does not fabricate missing values. The exact assignment-specific NOAA comfort-month count and County Health Rankings ages 25–44 education measure are not currently available in the automated build. Education uses a clearly labeled ACS age-25+ proxy. Rent uses the latest Zillow ZORI field in the PastEarth county compilation where available and ACS median gross rent only as a labeled fallback. Job outlook compares ACS 5-year estimates for employed residents in 2018 and 2023, not annual establishment jobs.

**Family distance.** Select a family county in the sidebar. The app calculates great-circle distance from Census representative county coordinates. The setting is optional and is not prefilled.''')
    if AUDIT.exists(): st.dataframe(pd.read_csv(AUDIT),use_container_width=True,hide_index=True)
    st.markdown('''**Sources**
- PastEarth county compilation (2026-11-24 build), sourced from Zillow Research, Census/ACS, NOAA/LOCA, EPA and FEMA. Reuse attribution: PastEarth Research (2026), *PastEarth US county indicators, data build 2026-11-24*.
- U.S. Census Bureau, American Community Survey 5-year Data Profiles, DP03 and DP02 (2018, 2023).
- U.S. Census Bureau, County Business Patterns 2023, NAICS 71.
- U.S. Census Bureau, 2025 Gazetteer county geography and coordinates (reference geography).

See `data_sources.md` for definitions, year differences, URLs and caveats.''')
