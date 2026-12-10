# Experimental protocol

The engine defines the scientific protocol in `src/hanoi_pm25/engine.py`; each run records its settings in `results/metadata.json` and `cache/run_config.json`. Output paths and worker count are CLI options. Dates, models, and training calendars remain explicit constants to preserve the supplied study.

| Calendar | Training selection |
| --- | --- |
| W1M, W3M, W1Y, W3Y | Trailing 1 month, 3 months, 1 year, 3 years |
| M_DAY | Matching calendar day in each of the previous 36 months |
| M_WEEK | Monday–Sunday week containing each monthly matching date |
| Y_DAY | Matching calendar day in each of the previous 3 years |
| Y_WEEK | Monday–Sunday week containing each yearly matching date |
| Y_MONTH | Calendar month containing each yearly matching date |

Selections move with each forecast day and are clipped to the preceding three years. Training origins and target hours both fall inside the selected periods and strictly precede the daily fit cutoff. Earlier observed test days may enter subsequent fits in this rolling evaluation. Feature lags are causal; time-series models retain gaps and condition their fitted state on the latest 48 hours during the day.

Each of nine calendars runs regression and classification with five models. Each combination produces three forecast horizons, yielding 270 test metric rows. Hyperparameters are fixed; validation selects models without using test scores. Classification predicts the PM2.5 NowCast component category, rather than a multi-pollutant AQI.

`metrics.csv` compares common observations across estimable combinations. `available_metrics.csv` retains each combination's own available observations. Missing fits and severe-event exclusions affect interpretation; inspect `fit_status.csv`, `coverage.csv`, and `test_class_support.csv`. Primary Macro-F1 averages actual-present categories, while all-six-category F1 is secondary. Scores across different horizons can use different label sets.

The generated report contains the detailed findings and figures. Incomplete history, two forecast stations, a short test period, temporal dependence, sparse high-pollution classes, and unknown reporting latency limit generalization.
