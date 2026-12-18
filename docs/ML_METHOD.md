# Multi-target predictive ML methodology (v1.2)

Each target is independently modeled one day ahead using Random Forest or XGBoost:
1. Effluent BOD (mg/L)
2. Effluent ammonia-nitrogen (mg/L as N)
3. Effluent nitrate-nitrogen (mg/L as N)
4. Daily aeration blower energy (kWh/day)
5. Ammonia removal percentage proxy = 100 * (influent NH4-N - effluent NH4-N) / influent NH4-N.

The fifth target is **not** a mechanistic nitrification rate or confirmation of complete nitrification. It is concentration-based and subject to hydraulics, assimilation, sampling timing, and other nitrogen pathways. The forecast is clipped to 0-100%; observations may fall outside this interval.

Predictors: target at t-1,t-2,t-3, its trailing three-day mean ending t-1, and previous-day flow, influent BOD, influent NH4-N, DO, temperature, calculated SRT. Target-day features are excluded. Daily observations must be continuous, aligned and representative; the MVP does not detect missing calendar dates or lab/SCADA timing mismatches.

Complete-case rows only; minimum 45 usable examples. Chronological 80/20 holdout, at least 35 train and 10 test. MAE, RMSE, and last-value persistence MAE are displayed. Model is refit on all complete rows for a next-day forecast. Models are not saved and are retrained on demand.

Models can perform poorly with short series, sensor errors, seasonality, operational changes or distribution shifts. Synthetic demonstration data do not establish field performance. No prediction intervals, automatic process changes, permit compliance predictions or causal recommendations. Validate against independent real-plant data before operational use.
