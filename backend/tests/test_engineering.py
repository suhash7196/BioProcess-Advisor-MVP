from engineering import calculate
P={'basin_volume_m3':2000,'screening_srt_min_days':8,'screening_do_min_mg_l':1.5,'screening_temp_min_c':12,'screening_nh4_max_mg_l':3}
def test_metrics():
 r={'flow_m3_d':5000,'influent_bod_mg_l':200,'effluent_bod_mg_l':20,'mlss_mg_l':3000,'mlvss_mg_l':2500,'waste_flow_m3_d':100,'waste_tss_mg_l':8000,'effluent_tss_mg_l':10,'blower_kwh':1200}
 x=calculate(r,P)
 assert x['fm_per_day']==0.2 and x['bod_removal_pct']==90 and x['energy_kwh_m3']==0.24
 assert abs(x['srt_days']-6000000/849000)<0.001
def test_missing():
 assert calculate({'flow_m3_d':100,'influent_bod_mg_l':100},P)['srt_days'] is None
