
import numpy as np
import pandas as pd

def normalize_columns(df):
    out=df.copy(); names=[]; seen={}
    for raw in out.columns:
        name=str(raw).strip().lower().replace("-","_").replace(" ","_") or "unnamed"
        seen[name]=seen.get(name,0)+1
        names.append(name if seen[name]==1 else f"{name}__{seen[name]}")
    out.columns=names
    return out

def num(s, default=0.0):
    return pd.to_numeric(s,errors="coerce").fillna(default)

def build_hotspot_scores(complaints,drainage,markets,inspections,weather):
    c=normalize_columns(complaints); d=normalize_columns(drainage)
    m=normalize_columns(markets); i=normalize_columns(inspections); w=normalize_columns(weather)

    cagg=c.groupby("zone",as_index=False).agg(
        complaint_volume=("complaint_count","sum"),
        repeat_complaint=("repeat_complaint_pressure_index","mean"),
        sanitation_pressure=("sanitation_pressure_index","mean"),
        food_attractant=("food_attractant_pressure_index","mean"),
        open_complaint_share=("status",lambda s:(s.astype(str).str.lower()=="open").mean())
    )
    dagg=d.groupby("zone",as_index=False).agg(
        drainage_blockage=("blockage_index","mean"),
        drainage_flow=("flow_effectiveness_index","mean"),
        drainage_harborage=("harborage_pressure_index","mean"),
        maintenance_overdue=("maintenance_overdue_days","mean")
    )
    magg=m.groupby("zone",as_index=False).agg(
        market_density=("market_density_index","mean"),
        food_vendor_count=("food_vendor_count","sum"),
        market_food_waste=("food_waste_pressure_index","mean"),
        storage_cleanliness_gap=("storage_cleanliness_gap_index","mean")
    )
    iagg=i.groupby("zone",as_index=False).agg(
        entry_point_pressure=("entry_point_pressure_index","mean"),
        harborage_sign=("harborage_sign_index","mean"),
        site_cleanliness_gap=("site_cleanliness_gap_index","mean"),
        inspection_gap_days=("days_since_last_inspection","mean"),
        major_sign_share=("rodent_sign_level",lambda s:(s.astype(str).str.lower()=="major signs").mean())
    )
    wagg=w.groupby("zone",as_index=False).agg(
        rainfall=("rainfall_mm","mean"), wetness=("wetness_index","mean"),
        temperature=("temperature_c","mean"), humidity=("humidity_index","mean"),
        rodent_favorability=("rodent_favorability_index","mean")
    )
    x=cagg.merge(dagg,on="zone").merge(magg,on="zone").merge(iagg,on="zone").merge(wagg,on="zone").fillna(0)

    cp=(.30*(num(x.complaint_volume)/max(float(num(x.complaint_volume).quantile(.9)),1)).clip(0,1)+
        .25*num(x.repeat_complaint)+.25*num(x.sanitation_pressure)+.20*num(x.open_complaint_share)).clip(0,1)
    dp=(.38*num(x.drainage_blockage)+.20*(1-num(x.drainage_flow))+.24*num(x.drainage_harborage)+
        .18*(num(x.maintenance_overdue)/21).clip(0,1)).clip(0,1)
    mp=(.35*num(x.market_density)+.25*(num(x.food_vendor_count)/max(float(num(x.food_vendor_count).quantile(.9)),1)).clip(0,1)+
        .25*num(x.market_food_waste)+.15*num(x.storage_cleanliness_gap)).clip(0,1)
    ip=(.28*num(x.entry_point_pressure)+.28*num(x.harborage_sign)+.24*num(x.site_cleanliness_gap)+
        .12*(num(x.inspection_gap_days)/12).clip(0,1)+.08*num(x.major_sign_share)).clip(0,1)
    wp=(.30*num(x.wetness)+.20*(num(x.rainfall)/80).clip(0,1)+.20*num(x.humidity)+.30*num(x.rodent_favorability)).clip(0,1)

    x["rodent_hotspot_score"]=(100*(.27*cp+.20*dp+.18*mp+.22*ip+.13*wp)).clip(0,100).round(1)
    x["risk_band"]=pd.cut(x["rodent_hotspot_score"],[-.1,24.9,49.9,74.9,100.1],
                          labels=["Low","Moderate","High","Critical"])
    x["primary_driver"]=np.select(
        [cp>=.72,ip>=.70,dp>=.70,mp>=.70,wp>=.70],
        ["Waste / sanitation complaint pressure","Inspection findings / site-condition pressure",
         "Drainage blockage / harborage pressure","Food-market and food-waste pressure",
         "Wet / warm environmental context"],
        default="Mixed hotspot conditions")
    return x
