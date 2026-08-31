
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st
from analytics import normalize_columns, build_hotspot_scores

st.set_page_config(page_title="Urban Rat-Infestation Early Warning System",page_icon="🐀",layout="wide")
ROOT=Path(__file__).resolve().parent; DATA=ROOT/"data"

st.markdown("""
<style>
.stApp{background:linear-gradient(180deg,#fbfdff,#f2f7fb 60%,#fff8ef);color:#213947}
.block-container{max-width:1600px;padding-top:1rem}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid #dbe6ec}
.hero{background:linear-gradient(135deg,#edf7ff,#f2f9f5 58%,#fff0dc);border:1px solid #dbe7ec;border-radius:30px;padding:30px 33px;margin-bottom:20px}
.hero h1{font-size:2.4rem;color:#213947!important;margin:.4rem 0 .6rem}
.hero p{color:#627986;max-width:1260px}
.eyebrow{font-size:.72rem;font-weight:900;letter-spacing:.16em;color:#376f98}
.pill{display:inline-block;background:#fff;border:1px solid #d9e5eb;border-radius:999px;padding:7px 12px;margin:10px 6px 0 0;font-size:.82rem;font-weight:790}
.card{background:#fff;border:1px solid #dfe8ed;border-radius:18px;padding:16px;box-shadow:0 9px 26px rgba(31,57,71,.04)}
.label{font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;font-weight:850;color:#788e9a}
.value{font-size:1.82rem;font-weight:880;color:#233b49;margin-top:4px}.sub{font-size:.77rem;color:#7d9099}
.section{font-size:1.18rem;font-weight:880;color:#27404f;margin:24px 0 11px}
.note{background:#fff8ec;border:1px solid #edddc2;border-radius:15px;padding:14px 16px;color:#6a5638}
</style>
""",unsafe_allow_html=True)

st.sidebar.markdown("## 🐀 UrbanShield Local")
st.sidebar.caption("Observe • Screen • Prioritize")
page=st.sidebar.radio("Workspace",[
"Dashboard","Waste Complaints","Drainage","Food Markets","Inspections","Weather Context",
"Zone Comparison","Priority Queue","Scenario Lab","Reports & Export"],label_visibility="collapsed")
st.sidebar.divider()

uploads=[
("waste-complaints","Upload authorized waste-complaints CSV","sample_waste_complaints.csv"),
("drainage","Upload drainage-conditions CSV","sample_drainage_conditions.csv"),
("markets","Upload food-market-density CSV","sample_food_market_density.csv"),
("inspections","Upload inspection-reports CSV","sample_inspection_reports.csv"),
("weather","Upload weather-context CSV","sample_weather_context.csv")
]
frames={}
for key,label,default in uploads:
    f=st.sidebar.file_uploader(label,type=["csv"],key=key)
    frames[key]=normalize_columns(pd.read_csv(f) if f else pd.read_csv(DATA/default))

req={
"waste-complaints":["complaint_id","complaint_date","zone","area_name","complaint_type","status","complaint_count","repeat_complaint_pressure_index","sanitation_pressure_index","food_attractant_pressure_index"],
"drainage":["drain_id","zone","drainage_status","blockage_index","flow_effectiveness_index","maintenance_overdue_days","harborage_pressure_index"],
"markets":["market_id","zone","market_type","market_density_index","food_vendor_count","food_waste_pressure_index","storage_cleanliness_gap_index","market_activity_level"],
"inspections":["inspection_id","inspection_date","zone","site_name","inspection_type","rodent_sign_level","entry_point_pressure_index","harborage_sign_index","site_cleanliness_gap_index","days_since_last_inspection"],
"weather":["date","zone","rainfall_mm","wetness_index","temperature_c","humidity_index","rodent_favorability_index"]}
errs=[]
for k,cols in req.items():
    miss=[c for c in cols if c not in frames[k].columns]
    if miss: errs.append(f"{k}: missing {', '.join(miss)}")
if errs: st.error("Input validation failed:\n\n"+"\n".join(errs)); st.stop()

try:
    scored=build_hotspot_scores(frames["waste-complaints"],frames["drainage"],frames["markets"],frames["inspections"],frames["weather"])
except Exception as e:
    st.error("The supplied records could not be processed safely."); st.exception(e); st.stop()

zones=["All"]+sorted(scored.zone.astype(str).unique())
bands=["All","Low","Moderate","High","Critical"]
zone=st.sidebar.selectbox("Zone",zones)
band=st.sidebar.selectbox("Hotspot band",bands)
minimum=st.sidebar.slider("Minimum hotspot score",0,100,0)
view=scored.copy()
if zone!="All": view=view[view.zone.astype(str)==zone]
if band!="All": view=view[view.risk_band.astype(str)==band]
view=view[view.rodent_hotspot_score>=minimum]
if view.empty: st.warning("No records match the current filters."); st.stop()

st.markdown("""<div class="hero"><div class="eyebrow">URBAN SANITATION • VECTOR CONTROL • LOCAL-FIRST</div>
<h1>Identify potential rodent hotspot conditions before they escalate.</h1>
<p>Combine waste complaints, drainage conditions, food-market density, inspection findings and weather context to highlight areas that may warrant qualified sanitation, pest-management or environmental-health review.</p>
<span class="pill">🗑️ Waste</span><span class="pill">🕳️ Drainage</span><span class="pill">🍜 Food Markets</span><span class="pill">🔎 Inspections</span><span class="pill">🌦️ Weather</span><span class="pill">📊 Explainable</span><span class="pill">🔒 Local</span></div>""",unsafe_allow_html=True)

cards=st.columns(5)
kpis=[
("Planning zones",view.zone.nunique(),"Zones in filter"),
("High / Critical",int((view.rodent_hotspot_score>=50).sum()),"Review-priority zones"),
("Critical",int((view.rodent_hotspot_score>=75).sum()),"Highest screening band"),
("Avg hotspot score",f"{view.rodent_hotspot_score.mean():.1f}","Mean screening signal"),
("Open complaints",int((frames["waste-complaints"].status.astype(str).str.lower()=="open").sum()),"Unresolved reports")]
for c,(a,b,d) in zip(cards,kpis):
    c.markdown(f'<div class="card"><div class="label">{a}</div><div class="value">{b}</div><div class="sub">{d}</div></div>',unsafe_allow_html=True)

if page=="Dashboard":
    st.markdown('<div class="section">Urban sanitation early-warning command view</div>',unsafe_allow_html=True)
    a,b,c=st.columns([1,1.25,1])
    with a:
        m=view.risk_band.astype(str).value_counts().rename_axis("band").reset_index(name="count")
        st.plotly_chart(px.pie(m,names="band",values="count",hole=.62,title="Hotspot-band distribution",template="plotly_white"),width="stretch")
    with b:
        st.plotly_chart(px.scatter(view,x="complaint_volume",y="rodent_hotspot_score",size="market_density",color="zone",
            hover_name="zone",hover_data=["drainage_blockage","food_attractant","harborage_sign","primary_driver"],
            range_y=[0,100],title="Complaint pressure × hotspot score",template="plotly_white"),width="stretch")
    with c:
        top=view.nlargest(8,"rodent_hotspot_score").sort_values("rodent_hotspot_score")
        st.plotly_chart(px.bar(top,x="rodent_hotspot_score",y="zone",orientation="h",color="primary_driver",
            text_auto=".0f",range_x=[0,100],title="Highest-priority zones",template="plotly_white"),width="stretch")
    d,e=st.columns(2)
    with d:
        st.plotly_chart(px.scatter(view,x="drainage_blockage",y="rodent_hotspot_score",size="maintenance_overdue",
            color="zone",text="zone",range_x=[0,1],range_y=[0,100],title="Drainage blockage × hotspot priority",
            template="plotly_white"),width="stretch")
    with e:
        st.plotly_chart(px.scatter(view,x="market_density",y="rodent_hotspot_score",size="food_vendor_count",
            color="zone",text="zone",range_x=[0,1],range_y=[0,100],title="Food-market density × hotspot priority",
            template="plotly_white"),width="stretch")
    st.dataframe(view.sort_values("rodent_hotspot_score",ascending=False),width="stretch",hide_index=True)
    vis=ROOT/"assets/urban_rat_dashboard_visual.svg"
    if vis.exists():
        with st.expander("Dashboard visual"): st.image(str(vis),width="stretch")

elif page=="Waste Complaints":
    cv=frames["waste-complaints"]; cv=cv[cv.zone.isin(view.zone.unique())]
    st.markdown('<div class="section">Waste complaint analytics</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a:
        agg=cv.groupby("complaint_type",as_index=False).complaint_count.sum().sort_values("complaint_count")
        st.plotly_chart(px.bar(agg,x="complaint_count",y="complaint_type",orientation="h",text_auto=True,title="Complaint volume by type",template="plotly_white"),width="stretch")
    with b:
        st.plotly_chart(px.scatter(cv,x="repeat_complaint_pressure_index",y="sanitation_pressure_index",size="complaint_count",color="status",range_x=[0,1],range_y=[0,1],title="Repeat complaints × sanitation pressure",template="plotly_white"),width="stretch")
    st.dataframe(cv,width="stretch",hide_index=True)

elif page=="Drainage":
    dv=frames["drainage"][frames["drainage"].zone.isin(view.zone.unique())]
    st.markdown('<div class="section">Drainage-condition analytics</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a: st.plotly_chart(px.scatter(dv,x="blockage_index",y="harborage_pressure_index",size="maintenance_overdue_days",color="drainage_status",range_x=[0,1],range_y=[0,1],title="Blockage × harborage pressure",template="plotly_white"),width="stretch")
    with b: st.plotly_chart(px.scatter(dv,x="flow_effectiveness_index",y="maintenance_overdue_days",size="blockage_index",color="drainage_status",range_x=[0,1],title="Drainage flow × maintenance backlog",template="plotly_white"),width="stretch")
    st.dataframe(dv,width="stretch",hide_index=True)

elif page=="Food Markets":
    mv=frames["markets"][frames["markets"].zone.isin(view.zone.unique())]
    st.markdown('<div class="section">Food-market and attractant analytics</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a: st.plotly_chart(px.scatter(mv,x="market_density_index",y="food_waste_pressure_index",size="food_vendor_count",color="market_type",range_x=[0,1],range_y=[0,1],title="Market density × food-waste pressure",template="plotly_white"),width="stretch")
    with b:
        agg=mv.groupby("zone",as_index=False).storage_cleanliness_gap_index.mean()
        st.plotly_chart(px.bar(agg,x="zone",y="storage_cleanliness_gap_index",text_auto=".2f",range_y=[0,1],title="Zone storage-cleanliness gap",template="plotly_white"),width="stretch")
    st.dataframe(mv,width="stretch",hide_index=True)

elif page=="Inspections":
    iv=frames["inspections"][frames["inspections"].zone.isin(view.zone.unique())]
    st.markdown('<div class="section">Inspection analytics</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a: st.plotly_chart(px.scatter(iv,x="entry_point_pressure_index",y="harborage_sign_index",size="site_cleanliness_gap_index",color="rodent_sign_level",range_x=[0,1],range_y=[0,1],title="Entry-point × harborage signs",template="plotly_white"),width="stretch")
    with b:
        agg=iv.groupby("inspection_type",as_index=False).days_since_last_inspection.mean()
        st.plotly_chart(px.bar(agg,x="inspection_type",y="days_since_last_inspection",text_auto=".1f",title="Inspection gap by type",template="plotly_white"),width="stretch")
    st.dataframe(iv,width="stretch",hide_index=True)

elif page=="Weather Context":
    wv=frames["weather"][frames["weather"].zone.isin(view.zone.unique())]
    st.markdown('<div class="section">Weather context analytics</div>',unsafe_allow_html=True)
    a,b=st.columns(2)
    with a: st.plotly_chart(px.scatter(wv,x="rainfall_mm",y="wetness_index",size="rodent_favorability_index",color="zone",range_x=[0,80],range_y=[0,1],title="Rainfall × wetness",template="plotly_white"),width="stretch")
    with b:
        daily=wv.groupby("date",as_index=False).agg(temperature=("temperature_c","mean"),humidity=("humidity_index","mean"),favorability=("rodent_favorability_index","mean"))
        st.plotly_chart(px.line(daily,x="date",y=["temperature","humidity","favorability"],markers=True,title="Weather context trend",template="plotly_white"),width="stretch")
    st.dataframe(wv,width="stretch",hide_index=True)

elif page=="Zone Comparison":
    z=view[["zone","rodent_hotspot_score","complaint_volume","drainage_blockage","market_density","entry_point_pressure","rodent_favorability","primary_driver"]]
    st.markdown('<div class="section">Zone comparison</div>',unsafe_allow_html=True)
    st.plotly_chart(px.scatter(z,x="market_density",y="rodent_hotspot_score",size="complaint_volume",color="zone",text="zone",range_x=[0,1],range_y=[0,100],title="Market density × hotspot score",template="plotly_white"),width="stretch")
    st.dataframe(z.sort_values("rodent_hotspot_score",ascending=False),width="stretch",hide_index=True)

elif page=="Priority Queue":
    st.markdown('<div class="section">Rodent hotspot priority-review queue</div>',unsafe_allow_html=True)
    q=view.sort_values("rodent_hotspot_score",ascending=False)
    st.dataframe(q,width="stretch",hide_index=True)
    st.download_button("⬇️ Download priority queue",q.to_csv(index=False).encode(),file_name="urban_rat_hotspot_priority_queue.csv",mime="text/csv")

elif page=="Scenario Lab":
    st.markdown('<div class="section">Urban Rat Hotspot Scenario Lab</div>',unsafe_allow_html=True)
    st.caption("Scenario weights change screening emphasis only; they do not establish infestation or disease transmission.")
    a,b,c,d,e=st.columns(5)
    with a: cw=st.slider("Complaint pressure",5,35,27)
    with b: dw=st.slider("Drainage pressure",5,30,20)
    with c: mw=st.slider("Market pressure",5,30,18)
    with d: iw=st.slider("Inspection pressure",5,30,22)
    with e: ww=st.slider("Weather context",5,25,13)
    w=np.array([cw,dw,mw,iw,ww],dtype=float); w/=w.sum()
    sc=view.copy()
    cp=(.30*(sc.complaint_volume/max(float(sc.complaint_volume.quantile(.9)),1)).clip(0,1)+.25*sc.repeat_complaint+.25*sc.sanitation_pressure+.20*sc.open_complaint_share).clip(0,1)
    dp=(.38*sc.drainage_blockage+.20*(1-sc.drainage_flow)+.24*sc.drainage_harborage+.18*(sc.maintenance_overdue/21).clip(0,1)).clip(0,1)
    mp=(.35*sc.market_density+.25*(sc.food_vendor_count/max(float(sc.food_vendor_count.quantile(.9)),1)).clip(0,1)+.25*sc.market_food_waste+.15*sc.storage_cleanliness_gap).clip(0,1)
    ip=(.28*sc.entry_point_pressure+.28*sc.harborage_sign+.24*sc.site_cleanliness_gap+.12*(sc.inspection_gap_days/12).clip(0,1)+.08*sc.major_sign_share).clip(0,1)
    wp=(.30*sc.wetness+.20*(sc.rainfall/80).clip(0,1)+.20*sc.humidity+.30*sc.rodent_favorability).clip(0,1)
    sc["scenario_score"]=(100*(w[0]*cp+w[1]*dp+w[2]*mp+w[3]*ip+w[4]*wp)).clip(0,100).round(1)
    sc["scenario_change"]=(sc.scenario_score-sc.rodent_hotspot_score).round(1)
    st.dataframe(sc[["zone","rodent_hotspot_score","scenario_score","scenario_change","complaint_volume","drainage_blockage","market_density"]],width="stretch",hide_index=True)
    st.download_button("⬇️ Download scenario CSV",sc.to_csv(index=False).encode(),file_name="urban_rat_hotspot_scenario.csv",mime="text/csv")

else:
    st.markdown('<div class="section">Reports & export</div>',unsafe_allow_html=True)
    for label,df,fn in [
        ("Scored zones",scored,"scored_zones.csv"),("Waste complaints",frames["waste-complaints"],"waste_complaints.csv"),
        ("Drainage conditions",frames["drainage"],"drainage_conditions.csv"),("Food-market density",frames["markets"],"food_market_density.csv"),
        ("Inspection reports",frames["inspections"],"inspection_reports.csv"),("Weather context",frames["weather"],"weather_context.csv")]:
        st.download_button("⬇️ Download "+label,df.to_csv(index=False).encode(),file_name=fn,mime="text/csv")

st.markdown("""<div class="note"><b>Important:</b> A higher score identifies a combination of local sanitation,
infrastructure, food-attractant, inspection and weather signals. It does not prove rodent infestation,
disease transmission, species presence, outbreak status or individual/public-health risk. Final pest-management,
sanitation, environmental-health and regulatory decisions require field verification and qualified professionals.</div>""",unsafe_allow_html=True)
