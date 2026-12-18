"""Advisory-only next-day multi-target predictions with chronological holdout testing."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

TARGETS={
 'effluent_bod':('effluent_bod_mg_l','Effluent BOD','mg/L'),
 'effluent_ammonia':('effluent_nh4_mg_l','Effluent ammonia-nitrogen','mg/L as N'),
 'effluent_nitrate':('effluent_no3_mg_l','Effluent nitrate-nitrogen','mg/L as N'),
 'aeration_energy':('blower_kwh','Daily blower energy','kWh/day'),
 'nitrification_performance':('nh4_removal_pct','Ammonia removal proxy','%')
}
OPERATING=['flow_m3_d','influent_bod_mg_l','influent_nh4_mg_l','do_mg_l','temperature_c','srt_days']

def prepare(records,target):
    if target not in TARGETS:raise ValueError('Unsupported target')
    if not records:raise ValueError('No observations')
    df=pd.DataFrame(records).sort_values('timestamp').reset_index(drop=True)
    column=TARGETS[target][0]
    for col in set(OPERATING+[column]):
        if col not in df:df[col]=np.nan
        df[col]=pd.to_numeric(df[col],errors='coerce')
    # All features are known no later than previous daily observation.
    x=pd.DataFrame(index=df.index)
    for n in (1,2,3):x[f'target_lag{n}']=df[column].shift(n)
    x['target_rolling3']=df[column].shift(1).rolling(3,min_periods=3).mean()
    for col in OPERATING:x[f'{col}_lag1']=df[col].shift(1)
    y=df[column]
    # Inference for the day AFTER last observation, not for the last recorded day.
    latest={f'target_lag{n}':df[column].iloc[-n] if len(df)>=n else np.nan for n in (1,2,3)}
    latest['target_rolling3']=df[column].iloc[-3:].mean() if len(df)>=3 and df[column].iloc[-3:].notna().all() else np.nan
    latest.update({f'{col}_lag1':df[col].iloc[-1] for col in OPERATING})
    return x,y,pd.DataFrame([latest],columns=x.columns)

def make_model(algorithm):
    if algorithm=='random_forest':
        return RandomForestRegressor(n_estimators=150,min_samples_leaf=3,max_features=.8,random_state=42,n_jobs=1)
    if algorithm=='xgboost':
        from xgboost import XGBRegressor
        return XGBRegressor(n_estimators=150,max_depth=3,learning_rate=.05,subsample=.9,colsample_bytree=.9,objective='reg:squarederror',random_state=42,n_jobs=1)
    raise ValueError('Algorithm must be random_forest or xgboost')

def predict_target(records,target,algorithm='random_forest'):
    x,y,next_x=prepare(records,target)
    valid=x.notna().all(axis=1)&y.notna()
    x=x.loc[valid].reset_index(drop=True);y=y.loc[valid].reset_index(drop=True)
    if len(x)<45:raise ValueError(f'Only {len(x)} complete examples; need at least 45 with three preceding target measurements and operating data')
    if next_x.isna().any().any():raise ValueError('Latest three target values and latest operating inputs must be complete')
    cut=max(35,int(len(x)*.8))
    if len(x)-cut<10:cut=len(x)-10
    model=make_model(algorithm)
    model.fit(x.iloc[:cut],y.iloc[:cut]);pred=model.predict(x.iloc[cut:]);actual=y.iloc[cut:].to_numpy()
    baseline=x.iloc[cut:]['target_lag1'].to_numpy()
    mae=float(mean_absolute_error(actual,pred));base=float(mean_absolute_error(actual,baseline))
    rmse=float(np.sqrt(mean_squared_error(actual,pred)))
    model=make_model(algorithm);model.fit(x,y)
    estimate=float(model.predict(next_x)[0])
    estimate=max(0.,min(100.,estimate)) if target=='nitrification_performance' else max(0.,estimate)
    label,unit=TARGETS[target][1:]
    warnings=[]
    if mae>=base:warnings.append('Did not outperform last-observation persistence on chronological holdout')
    if target=='nitrification_performance':warnings.append('Proxy is concentration-based NH4 removal, not nitrification rate or proof of complete nitrification')
    return {'target':target,'label':label,'unit':unit,'prediction':round(estimate,3),'mae':round(mae,3),'rmse':round(rmse,3),'baseline_mae':round(base,3),'beats_baseline':mae<base,'training_examples':cut,'holdout_examples':len(x)-cut,'last_observation':str(records[-1]['timestamp']),'warnings':warnings}

def predict_all(records,algorithm='random_forest'):
    make_model(algorithm) # validate model choice
    results=[]
    for target in TARGETS:
        try:results.append({'status':'ok',**predict_target(records,target,algorithm)})
        except ValueError as e:results.append({'status':'unavailable','target':target,'label':TARGETS[target][1],'unit':TARGETS[target][2],'reason':str(e)})
    return {'algorithm':algorithm,'predictions':results,'note':'Synthetic data are demonstration-only. All predictions are one day ahead, advisory-only, and require plant-specific validation.'}

def forecast_ammonia(records,algorithm='random_forest'):
    """Compatibility with MVP 1.1 API."""
    r=predict_target(records,'effluent_ammonia',algorithm)
    return {'algorithm':algorithm,'prediction_mg_l':r['prediction'],'test_mae_mg_l':r['mae'],'baseline_mae_mg_l':r['baseline_mae'],'test_rmse_mg_l':r['rmse'],'training_examples':r['training_examples'],'holdout_examples':r['holdout_examples'],'beats_persistence_baseline':r['beats_baseline'],'warnings':r['warnings']}
