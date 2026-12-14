# Methodology review: five passes

This is a self-review of the report against `src/hanoi_pm25/updated_pipeline.py`,
`src/hanoi_pm25/engine.py`, and the stored experiment protocol. It assesses the
clarity and fidelity of the description, not the statistical validity of the
research as a whole. Scores are judgment calls, not an independent evaluation.

## Rubric

The previous 19/20 score was too generous: it treated a dense description as
reproducible and did not penalize missing empirical evidence enough. It is
superseded by this stricter 100-point rubric. Each criterion has four checks
worth five points each; partial checks receive fewer than five points. The
scores below are self-assessed, not independent review results.

| Criterion (20 points each) | Checks (5 points each) | Before latest revision | After latest revision |
| --- | --- | ---: | ---: |
| Organization and logical flow | Overview; clear sequence; readable divisions; links between steps | 8 | 16 |
| Training data and preprocessing | Window and eligibility; feature construction; transformations and augmentation; untested assumptions | 11 | 16 |
| Model choice and training | Why each model; target; actual objective or split criterion; settings and limitations | 8 | 16 |
| Ensemble and outputs | Component forecasts; clipping and weights; reason for combination; evidence against components | 9 | 16 |
| Evaluation and reproducibility | Chronological selection; metrics and coverage; independent replication; availability and operational evidence | 9 | 10 |
| **Total** | | **45/100** | **74/100** |

The revised description is easier to follow and more explicit, but 74/100 is
still a provisional documentation score. It does not establish that the
pipeline is statistically robust, fully reproducible on another environment,
or better in deployment. The last criterion remains weak because independent
future evaluation and real-time availability checks have not been performed.

## Five review passes

1. **Temporal design:** The earlier description named the window but did not
   make the valid target and future-category requirements explicit. Added the
   change target, eligibility rules and the scope of quality flags, including
   the fact that flagged readings can remain in lag features.
2. **Preprocessing:** The earlier augmentation description hid how neighbours
   and synthetic rows are formed. Added the temporary imputation, standardized
   neighbour search, interpolation, and the retained source station ID. The
   possibility of cross-station interpolation remains an untested limitation.
3. **Training:** The earlier description listed hyperparameters but left the
   training objectives ambiguous. Distinguished the absolute-error XGBoost
   objective from the Random Forest squared-error split criterion, and recorded
   subsampling, bootstrap and seed settings.
4. **Inference:** The earlier text did not clearly distinguish direct forecast
   horizons from recursive category calculation. Made the clipping order, fixed
   unlearned averaging weights and absence of a separately trained classifier
   or class probabilities explicit.
5. **Evaluation:** The earlier text omitted the tuning order and did not make
   validation reuse sufficiently visible. Added candidate scoring, the common
   comparison set, selection bias and the unverified availability of real-time
   weather and station data.

## Remaining limitations

- Scores in this review describe the report, not empirical performance; they
  do not replace an independent methodological review.
- The test covers two stations and two weeks. Repeated model selection on the
  same validation period can overfit that period, and a later test does not by
  itself establish seasonal or operational generalization.
- No controlled ablation of augmentation, input lookback length or individual
  feature groups was run. Synthetic examples can mix stations while retaining
  the originating station label; their impact is unmeasured.
- Data-provider latency, historical forecast vintages and the operational
  availability of contemporaneous inputs have not been reconstructed.
- The source and results were inspected; the full 54-configuration training
  experiment was not rerun as part of this documentation revision.
