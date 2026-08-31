
from pathlib import Path
import sys
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from analytics import normalize_columns, build_hotspot_scores

def test_normalize_deduplicates():
    df=pd.DataFrame([[1,2,3]],columns=["Zone","Zone","Market Density"])
    assert list(normalize_columns(df).columns)==["zone","zone__2","market_density"]

def test_hotspot_score():
    c=pd.read_csv(ROOT/"data/sample_waste_complaints.csv")
    d=pd.read_csv(ROOT/"data/sample_drainage_conditions.csv")
    m=pd.read_csv(ROOT/"data/sample_food_market_density.csv")
    i=pd.read_csv(ROOT/"data/sample_inspection_reports.csv")
    w=pd.read_csv(ROOT/"data/sample_weather_context.csv")
    out=build_hotspot_scores(c,d,m,i,w)
    assert len(out)==6
    assert out.rodent_hotspot_score.between(0,100).all()
    assert out.risk_band.notna().all()
    assert out.primary_driver.notna().all()
    assert len(set(out.columns))==len(out.columns)
