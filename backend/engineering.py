def div(a,b):
    return round(a/b,4) if a is not None and b is not None and b>0 else None

def calculate(r,p):
    q=r.get('flow_m3_d'); bod=r.get('influent_bod_mg_l'); v=p['basin_volume_m3']
    fm=div(q*bod,v*r['mlvss_mg_l']) if q is not None and bod is not None and r.get('mlvss_mg_l') else None
    qw=r.get('waste_flow_m3_d'); xw=r.get('waste_tss_mg_l'); xe=r.get('effluent_tss_mg_l'); mlss=r.get('mlss_mg_l')
    srt=div(v*mlss,qw*xw+max(q-qw,0)*xe) if all(x is not None for x in (q,qw,xw,xe,mlss)) else None
    eb=r.get('effluent_bod_mg_l'); ni=r.get('influent_nh4_mg_l'); ne=r.get('effluent_nh4_mg_l')
    flags=[]
    if srt is not None and srt<p['screening_srt_min_days']: flags.append('SRT below site-configured screening threshold')
    if r.get('do_mg_l') is not None and r['do_mg_l']<p['screening_do_min_mg_l']: flags.append('DO below site-configured screening threshold')
    if r.get('temperature_c') is not None and r['temperature_c']<p['screening_temp_min_c']: flags.append('Low temperature screening indicator')
    if ne is not None and ne>p['screening_nh4_max_mg_l']: flags.append('Effluent ammonia above screening threshold')
    if srt is None or fm is None: flags.append('Missing inputs for SRT and/or F/M')
    return {'srt_days':srt,'fm_per_day':fm,'bod_removal_pct':round(100*(bod-eb)/bod,2) if bod and eb is not None else None,'nh4_removal_pct':round(100*(ni-ne)/ni,2) if ni and ne is not None else None,'energy_kwh_m3':div(r.get('blower_kwh'),q),'flags':flags}
