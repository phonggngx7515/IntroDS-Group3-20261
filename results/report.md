# Hanoi PM2.5: 18 pipelines and five models

Two tasks × nine training calendars = 18 pipelines; each compares XGBoost, RF, KNN, ARIMA and SARIMA (90 combinations, 270 test horizon rows). Forecast horizons are 1, 2 and 3 hours. No persistence, historical-copy prediction baseline or other model is included.

Training selection is rebuilt at 00:00 each forecast day. Calendar-day/week/month samples contain the matching date in earlier months or years; weeks run Monday–Sunday. Current periods are excluded and all periods are clipped to the prior three years. Identical selected training sets may reuse a cached fit. Models issue forecasts at 01:00, 07:00, 13:00 and 19:00.

Validation dates: 11, 18 and 24 November 2026. The rolling test covers 25 November–8 December 2026. Each day is forecast before its outcomes are observed; earlier test observations may enter later-day training. Hyperparameters are fixed; any model/pipeline selection uses validation only.

ML uses training-only imputation/scaling and causal weather/PM2.5/calendar features with station encoding. Selected rows and their target hours must both belong to the training calendar and precede the forecast day. Lag/rolling features use preceding readings as context. ARIMA/SARIMA fit selected station observations on their actual hourly grid, retaining all internal gaps; parameters stay fixed during the day while states condition on the latest 48 hours and observed intraday readings. Classification predicts the future VN_AQI PM2.5 NowCast component category, not overall multi-pollutant AQI.

## Coverage

| split      |   horizon |   expected_keys |   shared_keys |   estimable_combinations |   unavailable_combinations |   days_retained |
|:-----------|----------:|----------------:|--------------:|-------------------------:|---------------------------:|----------------:|
| validation |         1 |              24 |            24 |                       90 |                          0 |               3 |
| validation |         2 |              24 |            24 |                       90 |                          0 |               3 |
| validation |         3 |              24 |            24 |                       90 |                          0 |               3 |
| test       |         1 |             111 |            95 |                       90 |                          0 |              13 |
| test       |         2 |             112 |            96 |                       90 |                          0 |              13 |
| test       |         3 |             111 |            95 |                       90 |                          0 |              13 |

Scores below use one shared observation intersection across estimable combinations, separately for validation/test. Unavailable combinations are listed with missing scores, never zero. All-available metrics and fit-status logs are exported for auditing excluded observations.

The shared test excludes 16 valid observations per horizon, concentrated on 30 November–2 December, because the yearly-day ARIMA/SARIMA fits lack 12 selected observed hours on some dates. These exclusions remove several high-pollution cases. The comparison is conditional on this shared subset and can underrepresent severe events.

## Regression: MAE (µg/m³), lower is better

| pipeline   | case                     | model   |     1h |     2h |     3h |
|:-----------|:-------------------------|:--------|-------:|-------:|-------:|
| R_W1M      | Trailing 1 month         | XGBoost |  6.644 |  9.792 | 10.248 |
| R_W1M      | Trailing 1 month         | RF      |  7.324 | 10.419 | 10.750 |
| R_W1M      | Trailing 1 month         | KNN     |  9.155 | 11.785 | 12.351 |
| R_W1M      | Trailing 1 month         | ARIMA   |  5.499 |  9.567 | 11.118 |
| R_W1M      | Trailing 1 month         | SARIMA  |  5.193 |  9.256 | 10.945 |
| R_W3M      | Trailing 3 months        | XGBoost |  5.986 |  9.359 |  9.865 |
| R_W3M      | Trailing 3 months        | RF      |  6.852 |  9.948 | 10.422 |
| R_W3M      | Trailing 3 months        | KNN     |  8.958 | 11.773 | 12.665 |
| R_W3M      | Trailing 3 months        | ARIMA   |  5.406 |  9.378 | 10.965 |
| R_W3M      | Trailing 3 months        | SARIMA  |  5.205 |  9.272 | 11.103 |
| R_W1Y      | Trailing 1 year          | XGBoost |  5.635 |  9.150 |  9.837 |
| R_W1Y      | Trailing 1 year          | RF      |  6.039 |  9.518 | 10.152 |
| R_W1Y      | Trailing 1 year          | KNN     |  8.708 | 11.275 | 11.080 |
| R_W1Y      | Trailing 1 year          | ARIMA   |  5.368 |  9.283 | 10.525 |
| R_W1Y      | Trailing 1 year          | SARIMA  |  5.178 |  9.264 | 10.895 |
| R_W3Y      | Trailing 3 years         | XGBoost |  5.742 |  9.027 |  9.824 |
| R_W3Y      | Trailing 3 years         | RF      |  6.028 |  9.414 |  9.752 |
| R_W3Y      | Trailing 3 years         | KNN     |  8.440 | 10.724 | 10.629 |
| R_W3Y      | Trailing 3 years         | ARIMA   |  5.452 |  9.400 | 10.661 |
| R_W3Y      | Trailing 3 years         | SARIMA  |  5.194 |  9.302 | 10.958 |
| R_M_DAY    | Matching day each month  | XGBoost |  6.738 | 11.450 | 11.553 |
| R_M_DAY    | Matching day each month  | RF      |  7.503 | 11.075 | 11.139 |
| R_M_DAY    | Matching day each month  | KNN     | 10.557 | 12.740 | 12.948 |
| R_M_DAY    | Matching day each month  | ARIMA   |  5.244 |  9.384 | 10.514 |
| R_M_DAY    | Matching day each month  | SARIMA  |  5.691 | 10.990 | 12.775 |
| R_M_WEEK   | Matching week each month | XGBoost |  5.812 |  8.849 | 10.979 |
| R_M_WEEK   | Matching week each month | RF      |  6.188 |  9.407 | 10.122 |
| R_M_WEEK   | Matching week each month | KNN     | 10.246 | 12.882 | 12.196 |
| R_M_WEEK   | Matching week each month | ARIMA   |  5.413 |  9.488 | 10.864 |
| R_M_WEEK   | Matching week each month | SARIMA  |  5.164 |  9.324 | 11.118 |
| R_Y_DAY    | Matching day each year   | XGBoost |  9.552 | 15.708 | 16.708 |
| R_Y_DAY    | Matching day each year   | RF      | 12.726 | 15.905 | 15.599 |
| R_Y_DAY    | Matching day each year   | KNN     | 18.468 | 19.651 | 20.361 |
| R_Y_DAY    | Matching day each year   | ARIMA   | 15.405 | 24.739 | 27.173 |
| R_Y_DAY    | Matching day each year   | SARIMA  | 15.715 | 20.794 | 21.545 |
| R_Y_WEEK   | Matching week each year  | XGBoost |  6.073 | 10.072 | 12.830 |
| R_Y_WEEK   | Matching week each year  | RF      |  7.017 | 10.814 | 11.767 |
| R_Y_WEEK   | Matching week each year  | KNN     | 11.652 | 13.869 | 13.416 |
| R_Y_WEEK   | Matching week each year  | ARIMA   |  6.182 | 12.313 | 16.657 |
| R_Y_WEEK   | Matching week each year  | SARIMA  |  6.288 | 12.234 | 15.367 |
| R_Y_MONTH  | Matching month each year | XGBoost |  5.586 |  9.881 | 10.048 |
| R_Y_MONTH  | Matching month each year | RF      |  6.263 |  9.795 | 10.465 |
| R_Y_MONTH  | Matching month each year | KNN     | 11.678 | 13.945 | 13.971 |
| R_Y_MONTH  | Matching month each year | ARIMA   |  5.304 |  9.492 | 11.159 |
| R_Y_MONTH  | Matching month each year | SARIMA  |  5.468 | 10.041 | 12.040 |

## Classification: Macro-F1, higher is better

| pipeline   | case                     | model   |    1h |    2h |    3h |
|:-----------|:-------------------------|:--------|------:|------:|------:|
| C_W1M      | Trailing 1 month         | XGBoost | 0.893 | 0.800 | 0.591 |
| C_W1M      | Trailing 1 month         | RF      | 0.897 | 0.746 | 0.549 |
| C_W1M      | Trailing 1 month         | KNN     | 0.786 | 0.698 | 0.520 |
| C_W1M      | Trailing 1 month         | ARIMA   | 0.905 | 0.783 | 0.572 |
| C_W1M      | Trailing 1 month         | SARIMA  | 0.922 | 0.747 | 0.586 |
| C_W3M      | Trailing 3 months        | XGBoost | 0.882 | 0.771 | 0.597 |
| C_W3M      | Trailing 3 months        | RF      | 0.885 | 0.787 | 0.548 |
| C_W3M      | Trailing 3 months        | KNN     | 0.794 | 0.656 | 0.468 |
| C_W3M      | Trailing 3 months        | ARIMA   | 0.905 | 0.831 | 0.599 |
| C_W3M      | Trailing 3 months        | SARIMA  | 0.923 | 0.792 | 0.601 |
| C_W1Y      | Trailing 1 year          | XGBoost | 0.864 | 0.730 | 0.514 |
| C_W1Y      | Trailing 1 year          | RF      | 0.880 | 0.761 | 0.584 |
| C_W1Y      | Trailing 1 year          | KNN     | 0.792 | 0.707 | 0.506 |
| C_W1Y      | Trailing 1 year          | ARIMA   | 0.905 | 0.778 | 0.578 |
| C_W1Y      | Trailing 1 year          | SARIMA  | 0.941 | 0.758 | 0.583 |
| C_W3Y      | Trailing 3 years         | XGBoost | 0.847 | 0.738 | 0.540 |
| C_W3Y      | Trailing 3 years         | RF      | 0.899 | 0.763 | 0.590 |
| C_W3Y      | Trailing 3 years         | KNN     | 0.770 | 0.674 | 0.522 |
| C_W3Y      | Trailing 3 years         | ARIMA   | 0.905 | 0.807 | 0.570 |
| C_W3Y      | Trailing 3 years         | SARIMA  | 0.922 | 0.758 | 0.590 |
| C_M_DAY    | Matching day each month  | XGBoost | 0.897 | 0.778 | 0.499 |
| C_M_DAY    | Matching day each month  | RF      | 0.907 | 0.742 | 0.537 |
| C_M_DAY    | Matching day each month  | KNN     | 0.692 | 0.565 | 0.455 |
| C_M_DAY    | Matching day each month  | ARIMA   | 0.905 | 0.812 | 0.573 |
| C_M_DAY    | Matching day each month  | SARIMA  | 0.912 | 0.691 | 0.565 |
| C_M_WEEK   | Matching week each month | XGBoost | 0.850 | 0.722 | 0.551 |
| C_M_WEEK   | Matching week each month | RF      | 0.899 | 0.748 | 0.583 |
| C_M_WEEK   | Matching week each month | KNN     | 0.689 | 0.592 | 0.480 |
| C_M_WEEK   | Matching week each month | ARIMA   | 0.905 | 0.792 | 0.565 |
| C_M_WEEK   | Matching week each month | SARIMA  | 0.949 | 0.769 | 0.590 |
| C_Y_DAY    | Matching day each year   | XGBoost | 0.753 | 0.440 | 0.373 |
| C_Y_DAY    | Matching day each year   | RF      | 0.769 | 0.532 | 0.397 |
| C_Y_DAY    | Matching day each year   | KNN     | 0.390 | 0.305 | 0.273 |
| C_Y_DAY    | Matching day each year   | ARIMA   | 0.776 | 0.599 | 0.366 |
| C_Y_DAY    | Matching day each year   | SARIMA  | 0.764 | 0.525 | 0.351 |
| C_Y_WEEK   | Matching week each year  | XGBoost | 0.869 | 0.762 | 0.559 |
| C_Y_WEEK   | Matching week each year  | RF      | 0.878 | 0.716 | 0.605 |
| C_Y_WEEK   | Matching week each year  | KNN     | 0.492 | 0.506 | 0.438 |
| C_Y_WEEK   | Matching week each year  | ARIMA   | 0.943 | 0.716 | 0.402 |
| C_Y_WEEK   | Matching week each year  | SARIMA  | 0.921 | 0.718 | 0.500 |
| C_Y_MONTH  | Matching month each year | XGBoost | 0.848 | 0.786 | 0.581 |
| C_Y_MONTH  | Matching month each year | RF      | 0.907 | 0.770 | 0.575 |
| C_Y_MONTH  | Matching month each year | KNN     | 0.682 | 0.601 | 0.503 |
| C_Y_MONTH  | Matching month each year | ARIMA   | 0.931 | 0.778 | 0.530 |
| C_Y_MONTH  | Matching month each year | SARIMA  | 0.922 | 0.749 | 0.505 |

## Validation-selected models

| task   | pipeline   | case    | model   | validation_metric   |   validation_score |
|:-------|:-----------|:--------|:--------|:--------------------|-------------------:|
| reg    | R_M_DAY    | M_DAY   | KNN     | mae                 |             10.278 |
| reg    | R_M_WEEK   | M_WEEK  | RF      | mae                 |             10.626 |
| reg    | R_W1M      | W1M     | SARIMA  | mae                 |             10.437 |
| reg    | R_W1Y      | W1Y     | XGBoost | mae                 |              9.151 |
| reg    | R_W3M      | W3M     | RF      | mae                 |             10.289 |
| reg    | R_W3Y      | W3Y     | XGBoost | mae                 |              9.556 |
| reg    | R_Y_DAY    | Y_DAY   | KNN     | mae                 |             14.780 |
| reg    | R_Y_MONTH  | Y_MONTH | XGBoost | mae                 |              8.593 |
| reg    | R_Y_WEEK   | Y_WEEK  | KNN     | mae                 |             11.167 |
| class  | C_M_DAY    | M_DAY   | XGBoost | macro_f1            |              0.789 |
| class  | C_M_WEEK   | M_WEEK  | ARIMA   | macro_f1            |              0.786 |
| class  | C_W1M      | W1M     | ARIMA   | macro_f1            |              0.814 |
| class  | C_W1Y      | W1Y     | SARIMA  | macro_f1            |              0.797 |
| class  | C_W3M      | W3M     | ARIMA   | macro_f1            |              0.798 |
| class  | C_W3Y      | W3Y     | SARIMA  | macro_f1            |              0.797 |
| class  | C_Y_DAY    | Y_DAY   | ARIMA   | macro_f1            |              0.736 |
| class  | C_Y_MONTH  | Y_MONTH | ARIMA   | macro_f1            |              0.802 |
| class  | C_Y_WEEK   | Y_WEEK  | ARIMA   | macro_f1            |              0.790 |

## Analysis and limits

Validation selected **Y_MONTH/XGBoost** for reg: validation mae 8.593; mean test score across 1–3h 8.505. Test scores did not select this setting.

Validation selected **W1M/ARIMA** for class: validation macro_f1 0.814; mean test score across 1–3h 0.753. Test scores did not select this setting.

For XGBoost regression, mean test MAE is 8.207 with 1y and 8.198 with 3y. The close scores do not establish a reliable advantage for three years.

Monthly-week training improves mean regression MAE over monthly-day training for 3/3 ML models. Yearly-month training improves mean classification Macro-F1 over yearly-day training for 5/5 models. Wider blocks add more observed examples and variation; the effect remains model- and task-dependent.

Actual training availability at the first test date: 4946812: 1y=8,406, 3y=11,786, yearly day/week/month=24/151/679 observed hours; 6123215: 1y=8,531, 3y=8,902, yearly day/week/month=24/160/508 observed hours. A three-year requested lookback is not three complete years per station.

Median paired-hour Spearman correlations are 0.029 for monthly days and 0.038 for monthly weeks. Annual comparisons have only 4, 6 and 6 valid station/block correlations for day/week/month samples. These sparse, weak associations do not establish stable calendar repetition.

The shared test retains 95/96/95 observations at 1h/2h/3h and excludes 16/16/16. There are 8 unavailable fit-day records, on 2026-11-30, 2026-12-01, 2026-12-02. Historical gaps in the yearly-day case remove several high-pollution observations from the shared comparison. The all-available scores and fit logs remain available; these conditional scores can underrepresent severe events.

Actual category counts are 4/4/5 at 1h/2h/3h. Rất xấu has 0/0/1 cases, and Nguy hại has 0 across the three horizons. Macro-F1 uses actual-present classes, so compare models within a horizon; changes across horizons also reflect the averaging label set. All-six F1 is exported.

The evaluation covers two stations and a short rolling test. Temporal dependence, incomplete history and rare categories limit generalization. No statistical-significance or causal claim is made.

Test class support:

|   horizon |   Tốt |   Trung bình |   Kém |   Xấu |   Rất xấu |   Nguy hại |
|----------:|------:|-------------:|------:|------:|----------:|-----------:|
|         1 |    16 |           47 |    24 |     8 |         0 |          0 |
|         2 |    13 |           50 |    24 |     9 |         0 |          0 |
|         3 |    14 |           47 |    25 |     8 |         1 |          0 |


![data coverage](data_coverage.png)

![training calendar](training_calendar.png)

![monthly similarity](monthly_similarity.png)

![yearly similarity](yearly_similarity.png)

![model scores](model_scores.png)

![forecast trace](forecast_trace.png)

![class confusion](class_confusion.png)
