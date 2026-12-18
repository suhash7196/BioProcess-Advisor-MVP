# CSV / XLSX schema

Daily records, UTC timestamp. `blower_kwh` is **kWh consumed over the daily interval**, not instantaneous kW. The MVP does not align mixed-frequency SCADA and lab observations.

Required: `timestamp` (ISO date or datetime), `flow_m3_d` (>0), `influent_bod_mg_l` (>=0).

Optional numeric columns: `effluent_bod_mg_l`, `influent_nh4_mg_l`, `effluent_nh4_mg_l`, `effluent_no3_mg_l`, `mlss_mg_l`, `mlvss_mg_l`, `waste_flow_m3_d`, `waste_tss_mg_l`, `effluent_tss_mg_l`, `do_mg_l`, `temperature_c`, `blower_kwh`.

Concentrations are mg/L; ammonia is as N. Flows are m3/day, temperature Celsius, energy kWh/day. Other than temperature, all values must be nonnegative; MLVSS cannot exceed MLSS. Optional values may be blank. Matching timestamps are overwritten on import. Use one record per day and ensure measurements are representative of that day.

`effluent_no3_mg_l` is nitrate-nitrogen (NO3-N) mg/L as N. It is needed for the nitrate model.
