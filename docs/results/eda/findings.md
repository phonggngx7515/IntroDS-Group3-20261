# Data analysis results

# Part A. Exploratory data analysis and hypothesis tests

Every data-handling choice should answer to something observed in the data. This part
follows one chain throughout: **question → plot → test → decision**.

Two rules keep it honest:

1. **Development data only.** Everything below uses observations before 25 November 2026,
   the first test date. Designing the pipeline after looking at test data would be leakage.
2. **Effect sizes before p-values.** With tens of thousands of hourly readings almost any
   difference is "significant". Tests therefore run on daily or weekly aggregates where
   possible, report an effect size, and are corrected for multiple testing (Holm).

Development data: **10 Dec 2023 to 24 Nov 2026**, 6 stations, 65,180 observed station-hours.

## A1. How much of the record actually exists?

**Finding.** 60% of gaps last at most 3 hours, yet outages longer than a day hold
81% of all missing hours. Hour of day barely matters (Cramér's V = 0.078).

**Decision.** Interpolating targets would invent most of what is missing during long outages, so
targets stay missing; predictors get training-only median imputation plus a missing indicator.

## A2. What does a PM2.5 reading look like?

**Finding.** Skewness is 5.0 on the raw scale and -0.48 after `log1p`; the 99th
percentile is 159 µg/m³ and the maximum 975.

**Decision.** Report MAE (less tail-driven) beside RMSE, and treat a log-scale target as a
*candidate* to be verified by experiment (Part C), not assumed.

## A3. Sensor faults or real episodes?


<table id="T_e73aa">
  <thead>
    <tr>
      <th id="T_e73aa_level0_col0" class="col_heading level0 col0" >station</th>
      <th id="T_e73aa_level0_col1" class="col_heading level0 col1" >observed</th>
      <th id="T_e73aa_level0_col2" class="col_heading level0 col2" >zeros</th>
      <th id="T_e73aa_level0_col3" class="col_heading level0 col3" >flatline_hours (6h+)</th>
      <th id="T_e73aa_level0_col4" class="col_heading level0 col4" >isolated_spikes</th>
      <th id="T_e73aa_level0_col5" class="col_heading level0 col5" >p99.9</th>
      <th id="T_e73aa_level0_col6" class="col_heading level0 col6" >max</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td id="T_e73aa_row0_col0" class="data row0 col0" >2161292</td>
      <td id="T_e73aa_row0_col1" class="data row0 col1" >17496</td>
      <td id="T_e73aa_row0_col2" class="data row0 col2" >5</td>
      <td id="T_e73aa_row0_col3" class="data row0 col3" >0</td>
      <td id="T_e73aa_row0_col4" class="data row0 col4" >1</td>
      <td id="T_e73aa_row0_col5" class="data row0 col5" >130</td>
      <td id="T_e73aa_row0_col6" class="data row0 col6" >332</td>
    </tr>
    <tr>
      <td id="T_e73aa_row1_col0" class="data row1 col0" >2161306</td>
      <td id="T_e73aa_row1_col1" class="data row1 col1" >7980</td>
      <td id="T_e73aa_row1_col2" class="data row1 col2" >70</td>
      <td id="T_e73aa_row1_col3" class="data row1 col3" >75</td>
      <td id="T_e73aa_row1_col4" class="data row1 col4" >30</td>
      <td id="T_e73aa_row1_col5" class="data row1 col5" >763</td>
      <td id="T_e73aa_row1_col6" class="data row1 col6" >975</td>
    </tr>
    <tr>
      <td id="T_e73aa_row2_col0" class="data row2 col0" >4946811</td>
      <td id="T_e73aa_row2_col1" class="data row2 col1" >7829</td>
      <td id="T_e73aa_row2_col2" class="data row2 col2" >0</td>
      <td id="T_e73aa_row2_col3" class="data row2 col3" >0</td>
      <td id="T_e73aa_row2_col4" class="data row2 col4" >0</td>
      <td id="T_e73aa_row2_col5" class="data row2 col5" >227</td>
      <td id="T_e73aa_row2_col6" class="data row2 col6" >253</td>
    </tr>
    <tr>
      <td id="T_e73aa_row3_col0" class="data row3 col0" >4946812</td>
      <td id="T_e73aa_row3_col1" class="data row3 col1" >11786</td>
      <td id="T_e73aa_row3_col2" class="data row3 col2" >0</td>
      <td id="T_e73aa_row3_col3" class="data row3 col3" >0</td>
      <td id="T_e73aa_row3_col4" class="data row3 col4" >0</td>
      <td id="T_e73aa_row3_col5" class="data row3 col5" >138</td>
      <td id="T_e73aa_row3_col6" class="data row3 col6" >161</td>
    </tr>
    <tr>
      <td id="T_e73aa_row4_col0" class="data row4 col0" >4946813</td>
      <td id="T_e73aa_row4_col1" class="data row4 col1" >11187</td>
      <td id="T_e73aa_row4_col2" class="data row4 col2" >0</td>
      <td id="T_e73aa_row4_col3" class="data row4 col3" >0</td>
      <td id="T_e73aa_row4_col4" class="data row4 col4" >0</td>
      <td id="T_e73aa_row4_col5" class="data row4 col5" >225</td>
      <td id="T_e73aa_row4_col6" class="data row4 col6" >249</td>
    </tr>
    <tr>
      <td id="T_e73aa_row5_col0" class="data row5 col0" >6123215</td>
      <td id="T_e73aa_row5_col1" class="data row5 col1" >8902</td>
      <td id="T_e73aa_row5_col2" class="data row5 col2" >18</td>
      <td id="T_e73aa_row5_col3" class="data row5 col3" >7</td>
      <td id="T_e73aa_row5_col4" class="data row5 col4" >2</td>
      <td id="T_e73aa_row5_col5" class="data row5 col5" >257</td>
      <td id="T_e73aa_row5_col6" class="data row5 col6" >326</td>
    </tr>
  </tbody>
</table>


**Finding.** 62% of extreme readings coincide with other stations that are themselves above the
90th percentile; the remaining 38% are local and cannot be verified from this data.

**Decision.** Do not clip at a fixed ceiling, which would delete real episodes. Keep extremes and flag
isolated one-hour spikes (33 found) and flatlines. Station **2161306** stands out, with
most of the flatline hours and spikes and a maximum of 975; Part C tests whether removing its suspect readings helps.

## A4. Seasons, days and hours

**Findings.** The median winter day exceeds the median warm-season day by 11.6 µg/m³
(Cliff's δ = 0.28). The daily cycle is real, with Kendall's W = 0.03. Weekday minus weekend is
+0.3 µg/m³ (95% block-bootstrap interval -2.6 to +3.4).

**Decision.** Season is the dominant calendar signal, hour comes second, weekday contributes little.

## A5. Latent day types
An average hides the fact that days come in distinct *states*. Clustering each day's 24-hour
profile (network mean) exposes those latent regimes and shows what drives them.


<table id="T_a3c1c">
  <thead>
    <tr>
      <th class="blank level0" >&nbsp;</th>
      <th id="T_a3c1c_level0_col0" class="col_heading level0 col0" >temperature_2m</th>
      <th id="T_a3c1c_level0_col1" class="col_heading level0 col1" >relative_humidity_2m</th>
      <th id="T_a3c1c_level0_col2" class="col_heading level0 col2" >wind_speed_10m</th>
      <th id="T_a3c1c_level0_col3" class="col_heading level0 col3" >precipitation</th>
      <th id="T_a3c1c_level0_col4" class="col_heading level0 col4" >boundary_layer_height</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th id="T_a3c1c_level0_row0" class="row_heading level0 row0" >R1 clean</th>
      <td id="T_a3c1c_row0_col0" class="data row0 col0" >21.77</td>
      <td id="T_a3c1c_row0_col1" class="data row0 col1" >80.19</td>
      <td id="T_a3c1c_row0_col2" class="data row0 col2" >10.83</td>
      <td id="T_a3c1c_row0_col3" class="data row0 col3" >0.48</td>
      <td id="T_a3c1c_row0_col4" class="data row0 col4" >574.55</td>
    </tr>
    <tr>
      <th id="T_a3c1c_level0_row1" class="row_heading level0 row1" >R2 moderate</th>
      <td id="T_a3c1c_row1_col0" class="data row1 col0" >26.72</td>
      <td id="T_a3c1c_row1_col1" class="data row1 col1" >82.61</td>
      <td id="T_a3c1c_row1_col2" class="data row1 col2" >9.02</td>
      <td id="T_a3c1c_row1_col3" class="data row1 col3" >0.50</td>
      <td id="T_a3c1c_row1_col4" class="data row1 col4" >467.57</td>
    </tr>
    <tr>
      <th id="T_a3c1c_level0_row2" class="row_heading level0 row2" >R3 polluted</th>
      <td id="T_a3c1c_row2_col0" class="data row2 col0" >25.54</td>
      <td id="T_a3c1c_row2_col1" class="data row2 col1" >78.74</td>
      <td id="T_a3c1c_row2_col2" class="data row2 col2" >8.88</td>
      <td id="T_a3c1c_row2_col3" class="data row2 col3" >0.15</td>
      <td id="T_a3c1c_row2_col4" class="data row2 col4" >490.67</td>
    </tr>
    <tr>
      <th id="T_a3c1c_level0_row3" class="row_heading level0 row3" >R4 severe</th>
      <td id="T_a3c1c_row3_col0" class="data row3 col0" >22.02</td>
      <td id="T_a3c1c_row3_col1" class="data row3 col1" >74.38</td>
      <td id="T_a3c1c_row3_col2" class="data row3 col2" >7.06</td>
      <td id="T_a3c1c_row3_col3" class="data row3 col3" >0.03</td>
      <td id="T_a3c1c_row3_col4" class="data row3 col4" >431.82</td>
    </tr>
  </tbody>
</table>


**Finding.** The first principal component carries 74% of profile variance,
so days differ mainly in **level** rather than shape. A day stays in the previous day's regime 60% of the time.
Silhouette scores (k=2: 0.36, k=3: 0.30, k=4: 0.25, k=5: 0.20, k=6: 0.21, k=7: 0.18) show a continuum rather than
crisp clusters; k = 4 is a readable summary, not a claim of four natural classes.

**Decision.** The recent level (lags, rolling means) is the most valuable input.

## A6. How far does the past reach?


<table id="T_18f0c">
  <thead>
    <tr>
      <th id="T_18f0c_level0_col0" class="col_heading level0 col0" >station</th>
      <th id="T_18f0c_level0_col1" class="col_heading level0 col1" >ADF stat</th>
      <th id="T_18f0c_level0_col2" class="col_heading level0 col2" >ADF p</th>
      <th id="T_18f0c_level0_col3" class="col_heading level0 col3" >KPSS stat</th>
      <th id="T_18f0c_level0_col4" class="col_heading level0 col4" >KPSS p</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td id="T_18f0c_row0_col0" class="data row0 col0" >4946812</td>
      <td id="T_18f0c_row0_col1" class="data row0 col1" >-8.0796</td>
      <td id="T_18f0c_row0_col2" class="data row0 col2" >0.0000</td>
      <td id="T_18f0c_row0_col3" class="data row0 col3" >0.9576</td>
      <td id="T_18f0c_row0_col4" class="data row0 col4" >0.0100</td>
    </tr>
    <tr>
      <td id="T_18f0c_row1_col0" class="data row1 col0" >6123215</td>
      <td id="T_18f0c_row1_col1" class="data row1 col1" >-6.3880</td>
      <td id="T_18f0c_row1_col2" class="data row1 col2" >0.0000</td>
      <td id="T_18f0c_row1_col3" class="data row1 col3" >5.4668</td>
      <td id="T_18f0c_row1_col4" class="data row1 col4" >0.0100</td>
    </tr>
  </tbody>
</table>


**Finding.** At the two forecast stations persistence errs by 6.2, 10.0 and 12.3 µg/m³
at 1–3 h, whereas yesterday's value errs by 17.0. At short range the latest reading is far more informative
than the daily cycle.

ADF rejects a unit root while KPSS rejects a constant level: the series reverts, but toward a level that moves with
the season.

**Decision.** Persistence is the **mandatory baseline** (Part B). Lags of 1–3 h carry the signal; 24 h is secondary.
Predicting the *change* from the current value is a candidate target (Part C).

## A7. What does the weather add?

**Findings.** Ventilation correlates with daily PM2.5 at rho = -0.24. After rainy hours PM2.5 changes by
-0.2 µg/m³ relative to dry hours of the same day. Correlations with the **next 3 h change** are much weaker than
with the level (largest |rho| = 0.10).

**Decision.** Weather stays, but its short-range value has to be proven by ablation (Part C): much of what weather says
about the level is already contained in the latest reading.

## A8. Do the stations tell one story?

**Finding.** With season and hour removed, stations remain correlated (median rho = 0.62). The two forecast
stations differ in daily level by a median of +15.8 µg/m³.

A gap of this size between two sites of one city may reflect siting or sensor calibration; the data cannot separate them.

**Decision.** Pooling is justified by shared dynamics; a station indicator absorbs level differences. Current values of
neighbouring stations are a candidate feature (Part C).

## A9. Does the past still look like the present?

**Finding.** Median distance to the following fortnight: last 30 days **8.5**, same
season last year **8.8**, last 12 months **14.4**
(47 non-overlapping targets). Recent and season-matched history cannot be told apart (p = 0.12),
while a full year is clearly farther (p = 0.00043).

**Decision.** The training window is a real modelling choice and must be compared empirically, which is what the
nine calendars of the main experiment do. This test measures similarity of distributions, not forecast error.

## A10. Category balance and category persistence

**Finding.** The two most severe categories together make up 0.98% of hours,
and the category is unchanged one hour later 88% of the time.

**Decision.** Score with Macro-F1 (accuracy would reward ignoring rare levels), weight classes in training,
and compare against *category persistence*.

## A11. Anatomy of a pollution episode
What happens in the hours before PM2.5 turns bad? Every episode onset (the network mean crossing
80 µg/m³ after at least 24 h below it) is aligned at hour 0 and averaged.

**Finding.** 105 episode onsets. In the preceding 12 hours the ventilation anomaly has a median of
-261 m²/s (negative means stiller air than usual).

**Decision.** Add features that describe *accumulating* conditions (stagnation flag, boundary-layer and wind trends),
not only their current values.

## A12. When do sudden jumps happen?

**Finding.** A rise of more than 20 µg/m³ in 3 h occurs in 5.7% of hours and a fall of that size in
5.8%. These are the cases where persistence fails by construction.

**Decision.** Add momentum features (1 h and 2 h differences, acceleration) and report errors on high-PM2.5 cases
separately from the overall average.

## A13. How information decays, and where weather interacts

**Finding.** The cloud around the diagonal widens quickly with the lead time, and the wind and boundary-layer effects
combine: the most polluted cell is the one where both are small.

**Decision.** Build an explicit interaction (ventilation and its inverse) and a stagnation flag.

## A13b. Which gap-filling method could be trusted?
Real gaps cannot be scored, so artificial ones are cut into observed stretches and each method is
asked to rebuild them. Methods marked *uses the future* look at readings after the gap, which a
forecaster does not have.


<table id="T_e5f9e">
  <thead>
    <tr>
      <th class="index_name level0" >method</th>
      <th id="T_e5f9e_level0_col0" class="col_heading level0 col0" >forward fill</th>
      <th id="T_e5f9e_level0_col1" class="col_heading level0 col1" >linear interpolation (uses the future)</th>
      <th id="T_e5f9e_level0_col2" class="col_heading level0 col2" >month-hour median</th>
      <th id="T_e5f9e_level0_col3" class="col_heading level0 col3" >neighbour regression</th>
      <th id="T_e5f9e_level0_col4" class="col_heading level0 col4" >same hour yesterday</th>
    </tr>
    <tr>
      <th class="index_name level0" >gap</th>
      <th class="blank col0" >&nbsp;</th>
      <th class="blank col1" >&nbsp;</th>
      <th class="blank col2" >&nbsp;</th>
      <th class="blank col3" >&nbsp;</th>
      <th class="blank col4" >&nbsp;</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th id="T_e5f9e_level0_row0" class="row_heading level0 row0" >1</th>
      <td id="T_e5f9e_row0_col0" class="data row0 col0" >5.30</td>
      <td id="T_e5f9e_row0_col1" class="data row0 col1" >2.80</td>
      <td id="T_e5f9e_row0_col2" class="data row0 col2" >12.89</td>
      <td id="T_e5f9e_row0_col3" class="data row0 col3" >8.29</td>
      <td id="T_e5f9e_row0_col4" class="data row0 col4" >13.14</td>
    </tr>
    <tr>
      <th id="T_e5f9e_level0_row1" class="row_heading level0 row1" >3</th>
      <td id="T_e5f9e_row1_col0" class="data row1 col0" >8.49</td>
      <td id="T_e5f9e_row1_col1" class="data row1 col1" >5.54</td>
      <td id="T_e5f9e_row1_col2" class="data row1 col2" >13.09</td>
      <td id="T_e5f9e_row1_col3" class="data row1 col3" >8.35</td>
      <td id="T_e5f9e_row1_col4" class="data row1 col4" >12.47</td>
    </tr>
    <tr>
      <th id="T_e5f9e_level0_row2" class="row_heading level0 row2" >6</th>
      <td id="T_e5f9e_row2_col0" class="data row2 col0" >9.07</td>
      <td id="T_e5f9e_row2_col1" class="data row2 col1" >7.13</td>
      <td id="T_e5f9e_row2_col2" class="data row2 col2" >11.83</td>
      <td id="T_e5f9e_row2_col3" class="data row2 col3" >8.06</td>
      <td id="T_e5f9e_row2_col4" class="data row2 col4" >11.50</td>
    </tr>
    <tr>
      <th id="T_e5f9e_level0_row3" class="row_heading level0 row3" >12</th>
      <td id="T_e5f9e_row3_col0" class="data row3 col0" >11.39</td>
      <td id="T_e5f9e_row3_col1" class="data row3 col1" >8.78</td>
      <td id="T_e5f9e_row3_col2" class="data row3 col2" >13.53</td>
      <td id="T_e5f9e_row3_col3" class="data row3 col3" >8.31</td>
      <td id="T_e5f9e_row3_col4" class="data row3 col4" >13.91</td>
    </tr>
    <tr>
      <th id="T_e5f9e_level0_row4" class="row_heading level0 row4" >24</th>
      <td id="T_e5f9e_row4_col0" class="data row4 col0" >12.73</td>
      <td id="T_e5f9e_row4_col1" class="data row4 col1" >10.73</td>
      <td id="T_e5f9e_row4_col2" class="data row4 col2" >12.10</td>
      <td id="T_e5f9e_row4_col3" class="data row4 col3" >7.88</td>
      <td id="T_e5f9e_row4_col4" class="data row4 col4" >13.14</td>
    </tr>
    <tr>
      <th id="T_e5f9e_level0_row5" class="row_heading level0 row5" >48</th>
      <td id="T_e5f9e_row5_col0" class="data row5 col0" >14.52</td>
      <td id="T_e5f9e_row5_col1" class="data row5 col1" >11.87</td>
      <td id="T_e5f9e_row5_col2" class="data row5 col2" >12.14</td>
      <td id="T_e5f9e_row5_col3" class="data row5 col3" >8.01</td>
      <td id="T_e5f9e_row5_col4" class="data row5 col4" >13.82</td>
    </tr>
  </tbody>
</table>


**Reading.** Compare each causal method with linear interpolation: the difference is what a study gains on paper by
looking past the gap. **Decision.** Fill nothing in the target; for predictors prefer indicators, and test causal
fills in Part C.

## A13c. Demonstration: how preprocessing can leak the future
Prior work often smooths or decomposes a whole series before splitting it. Here the same linear model is
fitted twice: with a **causal** trend (past readings only) and with a **centred** trend (past and future).

**Finding.** Using future values lowers the error by 16% to 35% without any better modelling.
**Decision.** Every rolling statistic, filter and decomposition in this project is trailing only.

## A13d. Station fingerprints and a map of days

## A14. Hypothesis scorecard


<table id="T_c49eb">
  <thead>
    <tr>
      <th id="T_c49eb_level0_col0" class="col_heading level0 col0" >id</th>
      <th id="T_c49eb_level0_col1" class="col_heading level0 col1" >claim</th>
      <th id="T_c49eb_level0_col2" class="col_heading level0 col2" >test</th>
      <th id="T_c49eb_level0_col3" class="col_heading level0 col3" >p_holm</th>
      <th id="T_c49eb_level0_col4" class="col_heading level0 col4" >effect</th>
      <th id="T_c49eb_level0_col5" class="col_heading level0 col5" >verdict</th>
      <th id="T_c49eb_level0_col6" class="col_heading level0 col6" >decision</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td id="T_c49eb_row0_col0" class="data row0 col0" >H1</td>
      <td id="T_c49eb_row0_col1" class="data row0 col1" >Missingness is independent of hour of day</td>
      <td id="T_c49eb_row0_col2" class="data row0 col2" >chi-square</td>
      <td id="T_c49eb_row0_col3" class="data row0 col3" >6.4e-106</td>
      <td id="T_c49eb_row0_col4" class="data row0 col4" >Cramér's V = 0.078</td>
      <td id="T_c49eb_row0_col5" class="data row0 col5" >significant: depends on hour</td>
      <td id="T_c49eb_row0_col6" class="data row0 col6" >Never impute targets; keep missing flags for predictors</td>
    </tr>
    <tr>
      <td id="T_c49eb_row1_col0" class="data row1 col0" >H2</td>
      <td id="T_c49eb_row1_col1" class="data row1 col1" >Nov–Mar days are more polluted than Apr–Oct days</td>
      <td id="T_c49eb_row1_col2" class="data row1 col2" >Mann–Whitney U (daily)</td>
      <td id="T_c49eb_row1_col3" class="data row1 col3" >2.7e-12</td>
      <td id="T_c49eb_row1_col4" class="data row1 col4" >Cliff's δ = 0.28</td>
      <td id="T_c49eb_row1_col5" class="data row1 col5" >significant: supports</td>
      <td id="T_c49eb_row1_col6" class="data row1 col6" >Encode day of year; test season-matched history</td>
    </tr>
    <tr>
      <td id="T_c49eb_row2_col0" class="data row2 col0" >H3</td>
      <td id="T_c49eb_row2_col1" class="data row2 col1" >PM2.5 follows a daily cycle</td>
      <td id="T_c49eb_row2_col2" class="data row2 col2" >Friedman (24 hours x days)</td>
      <td id="T_c49eb_row2_col3" class="data row2 col3" >2.5e-135</td>
      <td id="T_c49eb_row2_col4" class="data row2 col4" >Kendall's W = 0.03</td>
      <td id="T_c49eb_row2_col5" class="data row2 col5" >significant: supports</td>
      <td id="T_c49eb_row2_col6" class="data row2 col6" >Keep sine/cosine hour features and the 24 h lag</td>
    </tr>
    <tr>
      <td id="T_c49eb_row3_col0" class="data row3 col0" >H4</td>
      <td id="T_c49eb_row3_col1" class="data row3 col1" >Weekdays and weekends have the same level</td>
      <td id="T_c49eb_row3_col2" class="data row3 col2" >Wilcoxon (paired weekly means)</td>
      <td id="T_c49eb_row3_col3" class="data row3 col3" >0.56</td>
      <td id="T_c49eb_row3_col4" class="data row3 col4" >+0.3 µg/m³ [-2.6, +3.4]</td>
      <td id="T_c49eb_row3_col5" class="data row3 col5" >not significant</td>
      <td id="T_c49eb_row3_col6" class="data row3 col6" >Day-of-week features are low priority</td>
    </tr>
    <tr>
      <td id="T_c49eb_row4_col0" class="data row4 col0" >H5</td>
      <td id="T_c49eb_row4_col1" class="data row4 col1" >Hourly PM2.5 has a unit root</td>
      <td id="T_c49eb_row4_col2" class="data row4 col2" >ADF (4946812)</td>
      <td id="T_c49eb_row4_col3" class="data row4 col3" >1.2e-11</td>
      <td id="T_c49eb_row4_col4" class="data row4 col4" >KPSS p = 0.01</td>
      <td id="T_c49eb_row4_col5" class="data row4 col5" >significant: no unit root</td>
      <td id="T_c49eb_row4_col6" class="data row4 col6" >No differencing; let a moving window absorb slow shifts</td>
    </tr>
    <tr>
      <td id="T_c49eb_row5_col0" class="data row5 col0" >H6</td>
      <td id="T_c49eb_row5_col1" class="data row5 col1" >Poorly ventilated days are more polluted</td>
      <td id="T_c49eb_row5_col2" class="data row5 col2" >Spearman (daily)</td>
      <td id="T_c49eb_row5_col3" class="data row5 col3" >3.7e-11</td>
      <td id="T_c49eb_row5_col4" class="data row5 col4" >rho = -0.24</td>
      <td id="T_c49eb_row5_col5" class="data row5 col5" >significant: supports</td>
      <td id="T_c49eb_row5_col6" class="data row5 col6" >Keep ventilation = wind x boundary-layer height</td>
    </tr>
    <tr>
      <td id="T_c49eb_row6_col0" class="data row6 col0" >H7</td>
      <td id="T_c49eb_row6_col1" class="data row6 col1" >3 h change differs between rainy and dry hours</td>
      <td id="T_c49eb_row6_col2" class="data row6 col2" >Wilcoxon (same-day pairs)</td>
      <td id="T_c49eb_row6_col3" class="data row6 col3" >0.26</td>
      <td id="T_c49eb_row6_col4" class="data row6 col4" >-0.2 µg/m³ over 3 h</td>
      <td id="T_c49eb_row6_col5" class="data row6 col5" >not significant</td>
      <td id="T_c49eb_row6_col6" class="data row6 col6" >No measurable short-range effect: expect little from rain</td>
    </tr>
    <tr>
      <td id="T_c49eb_row7_col0" class="data row7 col0" >H8</td>
      <td id="T_c49eb_row7_col1" class="data row7 col1" >The two forecast stations have the same daily level</td>
      <td id="T_c49eb_row7_col2" class="data row7 col2" >Wilcoxon (paired days)</td>
      <td id="T_c49eb_row7_col3" class="data row7 col3" >2.6e-54</td>
      <td id="T_c49eb_row7_col4" class="data row7 col4" >median difference +15.8 µg/m³</td>
      <td id="T_c49eb_row7_col5" class="data row7 col5" >significant: levels differ</td>
      <td id="T_c49eb_row7_col6" class="data row7 col6" >Pool stations, but keep station identity as a feature</td>
    </tr>
    <tr>
      <td id="T_c49eb_row8_col0" class="data row8 col0" >H9</td>
      <td id="T_c49eb_row8_col1" class="data row8 col1" >November has the same distribution every year</td>
      <td id="T_c49eb_row8_col2" class="data row8 col2" >Kruskal–Wallis (daily)</td>
      <td id="T_c49eb_row8_col3" class="data row8 col3" >2.6e-05</td>
      <td id="T_c49eb_row8_col4" class="data row8 col4" >medians 2024: 49, 2025: 22, 2026: 18</td>
      <td id="T_c49eb_row8_col5" class="data row8 col5" >significant: years differ</td>
      <td id="T_c49eb_row8_col6" class="data row8 col6" >Do not assume last year repeats; refit daily</td>
    </tr>
    <tr>
      <td id="T_c49eb_row9_col0" class="data row9 col0" >H10</td>
      <td id="T_c49eb_row9_col1" class="data row9 col1" >Recent 30 days and last year’s season are equally close to what comes next</td>
      <td id="T_c49eb_row9_col2" class="data row9 col2" >Wilcoxon (paired anchors)</td>
      <td id="T_c49eb_row9_col3" class="data row9 col3" >0.26</td>
      <td id="T_c49eb_row9_col4" class="data row9 col4" >medians 8.5 vs 8.8</td>
      <td id="T_c49eb_row9_col5" class="data row9 col5" >not significant</td>
      <td id="T_c49eb_row9_col6" class="data row9 col6" >Compare training windows empirically</td>
    </tr>
    <tr>
      <td id="T_c49eb_row10_col0" class="data row10 col0" >H11</td>
      <td id="T_c49eb_row10_col1" class="data row10 col1" >Recent 30 days and the last 12 months are equally close to what comes next</td>
      <td id="T_c49eb_row10_col2" class="data row10 col2" >Wilcoxon (paired anchors)</td>
      <td id="T_c49eb_row10_col3" class="data row10 col3" >0.0021</td>
      <td id="T_c49eb_row10_col4" class="data row10 col4" >medians 8.5 vs 14.4</td>
      <td id="T_c49eb_row10_col5" class="data row10 col5" >significant: they differ</td>
      <td id="T_c49eb_row10_col6" class="data row10 col6" >More history is not automatically better</td>
    </tr>
    <tr>
      <td id="T_c49eb_row11_col0" class="data row11 col0" >H12</td>
      <td id="T_c49eb_row11_col1" class="data row11 col1" >Ventilation in the 12 h before an episode is typical</td>
      <td id="T_c49eb_row11_col2" class="data row11 col2" >Wilcoxon (signed rank, episodes)</td>
      <td id="T_c49eb_row11_col3" class="data row11 col3" >0.009</td>
      <td id="T_c49eb_row11_col4" class="data row11 col4" >median anomaly -261 m²/s over 80 episodes</td>
      <td id="T_c49eb_row11_col5" class="data row11 col5" >significant: it is not typical</td>
      <td id="T_c49eb_row11_col6" class="data row11 col6" >Add stagnation and boundary-layer trend features</td>
    </tr>
  </tbody>
</table>


*How to read it.* "Claim" is the sentence under examination and "verdict" states what a small Holm-adjusted
p-value implies for it. Daily series remain autocorrelated, so p-values are optimistic; the effect sizes carry the
practical message.
