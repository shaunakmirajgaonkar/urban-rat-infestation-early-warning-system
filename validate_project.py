
from pathlib import Path
import pandas as pd
from analytics import normalize_columns, build_hotspot_scores

ROOT=Path(__file__).resolve().parent
c=normalize_columns(pd.read_csv(ROOT/"data/sample_waste_complaints.csv"))
d=normalize_columns(pd.read_csv(ROOT/"data/sample_drainage_conditions.csv"))
m=normalize_columns(pd.read_csv(ROOT/"data/sample_food_market_density.csv"))
i=normalize_columns(pd.read_csv(ROOT/"data/sample_inspection_reports.csv"))
w=normalize_columns(pd.read_csv(ROOT/"data/sample_weather_context.csv"))
out=build_hotspot_scores(c,d,m,i,w)
assert len(out)==6
assert out.rodent_hotspot_score.between(0,100).all()
assert out.risk_band.notna().all()
assert out.primary_driver.notna().all()
assert len(set(out.columns))==len(out.columns)
print("PASS: urban rat hotspot screening")
print("Zones:",len(out))
print("Score range:",out.rodent_hotspot_score.min(),"-",out.rodent_hotspot_score.max())
