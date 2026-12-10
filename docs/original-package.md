# Hanoi PM2.5: 18 pipelines

Open `IntroDS_Group3_18_pipelines.ipynb`. It contains executed results and all model/analysis code in two collapsed implementation cells.

- Two tasks: PM2.5 regression and future VN_AQI PM2.5 NowCast-component classification.
- Nine training calendars: trailing 1m, 3m, 1y, 3y; matching historical calendar day/week every month; matching historical calendar day/week/month every year.
- Each forecast date rebuilds its own training selection. Weeks run Monday–Sunday. Monthly steps are 1–36 months; yearly steps are 1–3 years; intervals are clipped to the preceding three years.
- Five models per pipeline: XGBoost, Random Forest, KNN, ARIMA and SARIMA. Total: 18 pipelines, 90 model–pipeline combinations, 270 test horizon rows.
- Models refit daily before forecasting at 01:00, 07:00, 13:00 and 19:00, with 1–3-hour horizons. Identical training selections can reuse a cached fit. Time-series internal gaps remain on the actual hourly grid.

## Run

Extract the complete ZIP and open the notebook, or upload the notebook to Colab. In a fresh Colab runtime, upload this complete ZIP when the data-loader cell prompts. It restores the data and measured results; no API key is needed. `USE_SAVED_RESULTS=True` reads the cached measured predictions and regenerates tables/figures. Set it to `False` to refit the models. Install `requirements.txt` for the recorded reproduction versions; timing and floating-point results vary across systems.

For a script run:

```bash
pip install -r requirements.txt
python run_all.py
python analyze_results.py
```

`run_all.py` resumes completed compute jobs. Remove or move the cache directory before changing the protocol, source data or model settings. The notebook's verification checks enforce the 18/90/270 counts and consistent targets.

## Outputs

- `results/synthesized_table.csv`: all 90 combinations, with 1h/2h/3h primary scores.
- `results/metrics.csv`: full MAE/RMSE/R² and classification metrics.
- `results/available_metrics.csv`: scores on each combination's available observations.
- `results/coverage.csv`, `fit_status.csv`, `training_availability.csv`, `selected_intervals.csv`: missingness and selection audit.
- `results/predictions.csv`, `common_predictions.csv`: raw forecasts and the shared comparison subset.
- `results/validation_winners.csv`: models selected using validation.
- Seven PNG figures, class support, environment metadata and `results/report.md`.

## Evidence limits

The source snapshot contains real OpenAQ PM2.5 and Open-Meteo weather through 9 December 2026. No station has three complete years. The two forecast stations supply especially little annual-day data. Eight daily ARIMA/SARIMA fits have fewer than 12 selected observed hours and are unavailable. The common test therefore retains 95/96/95 observations at 1h/2h/3h from full valid sets of 111/112/111. Exclusions on 30 November–2 December remove several high-pollution cases; retain the all-available metrics when interpreting rankings.

The shared test has four actual categories at 1h/2h and five at 3h. Rất xấu has 0/0/1 cases; Nguy hại is absent. Primary Macro-F1 averages actual-present categories; all-six F1 is also exported. Compare methods within a horizon. There are no confidence intervals or claims of statistical significance or causality. Current weather/readings are assumed available at issue time; provider reporting latency and weather-vintage delays were not reconstructed.
