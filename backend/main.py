import io, os, html
from datetime import datetime, timezone
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from engineering import calculate
from ml import forecast_ammonia, predict_all

app=FastAPI(title='BioProcess Advisor MVP 1.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173'],allow_methods=['*'],allow_headers=['*'])
engine=create_engine(os.getenv('DATABASE_URL','postgresql+psycopg://bio:localonly@localhost:5432/bio'),pool_pre_ping=True)
COLS=['flow_m3_d','influent_bod_mg_l','effluent_bod_mg_l','influent_nh4_mg_l','effluent_nh4_mg_l','effluent_no3_mg_l','mlss_mg_l','mlvss_mg_l','waste_flow_m3_d','waste_tss_mg_l','effluent_tss_mg_l','do_mg_l','temperature_c','blower_kwh']
DEFAULT={'name':'Demo Activated Sludge Plant','basin_volume_m3':2000,'screening_srt_min_days':8,'screening_do_min_mg_l':1.5,'screening_temp_min_c':12,'screening_nh4_max_mg_l':3,'electricity_usd_kwh':0.12}
class Config(BaseModel):
    name:str=Field(min_length=1,max_length=150)
    basin_volume_m3:float=Field(gt=0)
    screening_srt_min_days:float=Field(gt=0)
    screening_do_min_mg_l:float=Field(ge=0)
    screening_temp_min_c:float=Field(ge=-5,le=45)
    screening_nh4_max_mg_l:float=Field(ge=0)
    electricity_usd_kwh:float=Field(ge=0)

@app.on_event('startup')
def start():
    with engine.begin() as c:
        c.execute(text('CREATE EXTENSION IF NOT EXISTS timescaledb'))
        c.execute(text('CREATE TABLE IF NOT EXISTS config (id int PRIMARY KEY, payload jsonb NOT NULL)'))
        c.execute(text('CREATE TABLE IF NOT EXISTS observations (timestamp timestamptz PRIMARY KEY, payload jsonb NOT NULL)'))
        c.execute(text("SELECT create_hypertable('observations','timestamp',if_not_exists=>TRUE,migrate_data=>TRUE)"))
        c.execute(text('INSERT INTO config VALUES (1,CAST(:p AS jsonb)) ON CONFLICT (id) DO NOTHING'),{'p':__import__('json').dumps(DEFAULT)})

def config():
    with engine.connect() as c: return c.execute(text('SELECT payload FROM config WHERE id=1')).scalar_one()

@app.get('/api/config')
def get_config(): return config()

@app.put('/api/config')
def put_config(p:Config):
    with engine.begin() as c:c.execute(text('UPDATE config SET payload=CAST(:p AS jsonb) WHERE id=1'),{'p':p.model_dump_json()})
    return p

def ingest(df):
    df.columns=[str(c).strip().lower() for c in df.columns]
    if any(k not in df for k in ['timestamp','flow_m3_d','influent_bod_mg_l']):raise HTTPException(422,'Required: timestamp, flow_m3_d, influent_bod_mg_l')
    if len(df)>100000 or len(df)==0:raise HTTPException(422,'Expected 1 to 100,000 records')
    try:
        df['timestamp']=pd.to_datetime(df['timestamp'],utc=True,errors='raise')
        if df['timestamp'].isna().any():raise ValueError('Blank timestamp')
        for k in COLS:
            if k not in df:df[k]=None
            df[k]=pd.to_numeric(df[k],errors='raise')
            if df[k].isin([float('inf'),float('-inf')]).any():raise ValueError('Infinite value')
            if k!='temperature_c' and (df[k].dropna()<0).any():raise ValueError('Negative '+k)
        if df[['flow_m3_d','influent_bod_mg_l']].isna().any().any() or (df['flow_m3_d']<=0).any():raise ValueError('Invalid required numeric values')
        if (df['mlvss_mg_l']>df['mlss_mg_l']).any():raise ValueError('MLVSS exceeds MLSS')
    except Exception as e:raise HTTPException(422,str(e))
    import json
    df=df.drop_duplicates('timestamp',keep='last')
    with engine.begin() as c:
        for _,r in df.iterrows():
            values={k:(None if pd.isna(r[k]) else float(r[k])) for k in COLS}
            c.execute(text('INSERT INTO observations VALUES (:t,CAST(:p AS jsonb)) ON CONFLICT(timestamp) DO UPDATE SET payload=EXCLUDED.payload'),{'t':r['timestamp'].to_pydatetime(),'p':json.dumps(values)})
    return {'imported':len(df)}

@app.post('/api/import')
async def upload(file:UploadFile=File(...)):
    b=await file.read()
    if len(b)>15000000:raise HTTPException(413,'Max file size 15 MB')
    try:
        if (file.filename or '').lower().endswith('.csv'):df=pd.read_csv(io.BytesIO(b))
        elif (file.filename or '').lower().endswith('.xlsx'):df=pd.read_excel(io.BytesIO(b),engine='openpyxl')
        else:raise HTTPException(415,'Only CSV/XLSX')
    except HTTPException:raise
    except Exception as e:raise HTTPException(422,str(e))
    return ingest(df)

@app.post('/api/sample')
def sample():return ingest(pd.read_csv('/app/sample_data/synthetic_daily.csv'))

def records():
    with engine.connect() as c:rows=c.execute(text('SELECT timestamp,payload FROM observations ORDER BY timestamp DESC LIMIT 365')).all()
    p=config()
    return [dict(timestamp=t.isoformat(),**v,**calculate(v,p)) for t,v in reversed(rows)]

@app.get('/api/records')
def get_records():return records()

@app.get('/api/summary')
def summary():
    r=records()
    def avg(k):
        v=[x[k] for x in r if x.get(k) is not None]
        return round(sum(v)/len(v),3) if v else None
    return {'count':len(r),'avg_srt':avg('srt_days'),'avg_fm':avg('fm_per_day'),'avg_bod_removal':avg('bod_removal_pct'),'avg_energy_intensity':avg('energy_kwh_m3'),'total_blower_kwh':round(sum(x['blower_kwh'] or 0 for x in r),2),'latest':r[-1] if r else None}

@app.get('/api/report/{year}/{month}',response_class=HTMLResponse)
def report(year:int,month:int):
    if not 2000<=year<=2100 or not 1<=month<=12:raise HTTPException(422,'Invalid month')
    rr=[r for r in records() if r['timestamp'].startswith(f'{year}-{month:02d}')]
    p=config()
    metrics=['flow_m3_d','influent_bod_mg_l','effluent_bod_mg_l','srt_days','fm_per_day','bod_removal_pct','effluent_nh4_mg_l','energy_kwh_m3','blower_kwh']
    cells=[]
    for k in metrics:
        vals=[r[k] for r in rr if r.get(k) is not None]
        value=f'{sum(vals)/len(vals):.3f}' if vals else 'N/A'
        cells.append('<tr><td>'+html.escape(k)+'</td><td>'+value+'</td></tr>')
    flags=sorted(set(f for r in rr for f in r['flags']))
    return '<html><head><title>Monthly process report</title><style>body{font:16px Arial;max-width:800px;margin:40px auto;color:#17324d}td,th{border:1px solid #ccc;padding:9px}table{border-collapse:collapse;width:100%}</style></head><body><h1>BioProcess Advisor | Monthly Report</h1><h2>'+html.escape(p['name'])+'</h2><p>'+f'{year}-{month:02d} | {len(rr)} records'+'</p><table><tr><th>Indicator</th><th>Mean</th></tr>'+''.join(cells)+'</table><h3>Screening flags observed</h3><ul>'+''.join('<li>'+html.escape(f)+'</li>' for f in flags)+'</ul><p>Advisory-only; no compliance determination. Daily data assumed. Engineering review required.</p><p>Use browser Print > Save as PDF.</p></body></html>'


@app.post('/api/ml/forecast')
def ml_forecast(algorithm:str='random_forest'):
    """Train and chronologically backtest on stored daily observations, then forecast one day ahead."""
    try:
        return forecast_ammonia(records(),algorithm)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc))


@app.post('/api/ml/forecasts')
def ml_forecasts(algorithm:str='random_forest'):
    try:return predict_all(records(),algorithm)
    except ValueError as exc:raise HTTPException(422,detail=str(exc))
