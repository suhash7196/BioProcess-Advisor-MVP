# BioProcess Advisor MVP 1.2

A runnable local-first **advisory-only** prototype for biological activated-sludge treatment. Includes React/TypeScript + Plotly, Python/FastAPI + Pandas/NumPy, PostgreSQL + TimescaleDB, CSV/XLSX import, engineering calculations, rule-based screening, aeration energy trends and printable monthly HTML reports. **Scikit-learn Random Forest and XGBoost are implemented for on-demand next-day effluent NH4-N forecasts, with chronological holdout backtesting against a persistence baseline.** Azure deployment is documented, not performed.

## Run
1. Install Docker Desktop with Compose v2.
2. Extract ZIP and run `docker compose up --build` from the project folder.
3. Open http://localhost:5173 and click **Load sample data**.
4. API docs: http://localhost:8000/docs.
5. Upload daily CSV or XLSX using `docs/DATA_DICTIONARY.md` schema; or download the CSV template from the UI.
6. Choose a month, open printable report, and use browser Print > Save as PDF.

## Engineering limitations
- F/M = Q * influent BOD / (aeration basin volume * MLVSS), day^-1.
- SRT = basin volume * MLSS / (waste flow * waste TSS + estimated effluent flow * effluent TSS). Effluent flow approximated by influent flow minus wasting flow; clarifier and other solids inventories excluded. Verify before real use.
- BOD and NH4 removal are concentration-based percentages, not mass-balance removal.
- Blower kWh per m3 assumes each observation represents a daily interval; data must be pre-aggregated/aligned.
- Alerts use user-configured screening thresholds, **not universal safe operating limits** or compliance decisions.
- Synthetic sample data are generated for demonstration, not real plant data.
- No automated control, process simulation, authentication, audit logs, multi-tenancy, security hardening or production readiness. Do not expose publicly or use to make unattended process changes.

## Tests
From `backend/`: `pytest -q` (with dependencies installed). To run via Docker: `docker compose run --rm api pytest -q`.

## Next steps
Validate with actual SCADA/lab data; add sampling-frequency and instrument QA, site-specific process configuration, versioned calculation audit trail, authentication, backups and engineering review. See `docs/AZURE.md`.

## Predictive ML in version 1.1

After loading at least ~48 complete daily records (the exact requirement is 45 complete lagged examples), choose Random Forest or XGBoost and click **Train, backtest & forecast**. The backend builds lagged features from the three previous days of effluent NH4-N and the prior day's flow, influent NH4-N, DO, temperature and calculated SRT. It trains on the earlier 80% of complete observations and tests on the later 20% (minimum 10 holdout observations). The interface reports MAE, RMSE, and a last-value persistence baseline, then refits on all complete examples to predict the next day's effluent NH4-N.

This does **not** use tomorrow's unknown influent or control values. The prediction is not a compliance forecast. If the model does not outperform persistence, the app explicitly warns you. No model artifacts are persisted, and training runs each time you click the button. Real-plant validation and drift monitoring are required before operational use. Synthetic sample data are demonstration-only and do not establish predictive performance.

## Version 1.2: Five independent predictive models

The **Predictive machine learning** section now trains next-day forecasts for effluent BOD, ammonia-nitrogen, nitrate-nitrogen, blower energy consumption, and ammonia-removal percentage (a *proxy* for nitrification performance, not a mechanistic nitrification rate). Choose Random Forest or XGBoost, then **Train & evaluate all five models**. Each result shows prediction, holdout MAE/RMSE, persistence MAE, and missing-data warnings. Nitrate column `effluent_no3_mg_l` is in the import schema and synthetic demonstration data.

See `docs/ML_METHOD.md` for features, leakage safeguards and validation limitations. No automated control. All included sample data are synthetic.

**Upgrade note:** If migrating from v1.1, rebuild containers with `docker compose up --build` and click **Load sample data** again to upsert the added synthetic nitrate column. Real data need a nitrate-N field for that forecast.
