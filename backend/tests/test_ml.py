from datetime import date,timedelta
import pytest
from ml import prepare,predict_target,predict_all

def sample(n=90):
    rows=[]
    for i in range(n):
        nh4=1.5+(i%7)*.1
        rows.append({'timestamp':str(date(2026,1,1)+timedelta(days=i)),
          'effluent_nh4_mg_l':nh4,'effluent_bod_mg_l':14+(i%6),
          'effluent_no3_mg_l':8+(i%8)*.2,'blower_kwh':1000+(i%9)*20,
          'nh4_removal_pct':100*(30-nh4)/30,'flow_m3_d':4800+i,
          'influent_bod_mg_l':200,'influent_nh4_mg_l':30,
          'do_mg_l':2.0,'temperature_c':20,'srt_days':10})
    return rows

def test_lag_no_leakage():
    x,y,nxt=prepare(sample(10),'effluent_bod')
    assert x.loc[3,'target_lag1']==y.loc[2]
    assert x.loc[3,'target_lag3']==y.loc[0]
    assert nxt.iloc[0]['target_lag1']==y.iloc[-1]

@pytest.mark.parametrize('algorithm',['random_forest','xgboost'])
def test_all_five(algorithm):
    results=predict_all(sample(),algorithm)['predictions']
    assert len(results)==5
    for r in results:
        assert r['status']=='ok',r
        assert r['holdout_examples']>=10
        assert r['prediction']>=0

def test_missing_nitrate():
    r=sample()
    for x in r:x['effluent_no3_mg_l']=None
    result=predict_all(r)['predictions']
    assert next(x for x in result if x['target']=='effluent_nitrate')['status']=='unavailable'
    assert all(x['status']=='ok' for x in result if x['target']!='effluent_nitrate')

def test_short_data():
    with pytest.raises(ValueError):predict_target(sample(12),'effluent_bod')
