# Hanoi PM2.5 forecasting — IntroDS Group 3

Compare **18 task–calendar pipelines**: two outputs × nine historical training calendars. The updated experiment evaluates five base model families—XGBoost, Random Forest, KNN, ARIMA and SARIMA—plus an equal-weight XGBoost–Random Forest ensemble. Each of the 54 model/calendar configurations forecasts PM2.5 concentration and derives its future VN_AQI PM2.5 NowCast-component category at 1, 2 and 3 hours ahead.

The repository includes the source snapshot, refreshed predictions and fit audits, historical reference artifacts, report figures and executed notebooks. Start with the [current report](docs/main.pdf) or [refreshed-results notebook](notebooks/Updated_Final_Results.ipynb).

The current [LaTeX report](docs/main.tex) and [PDF](docs/main.pdf) present the updated study. Sections 1–4 retain the team's introduction, literature review, preparation and formulation. Sections 5–7 define the nine calendars, diagram the final method, compare all six models under the selected W3M calendar, and evaluate the nine calendars with the ensemble held fixed.

## Updated final experiment

The final notebook's 60-feature, screened and augmented change-prediction pipeline is implemented in `src/hanoi_pm25/updated_pipeline.py`. The nine calendars compare XGBoost, Random Forest, KNN, their equal-weight ensemble, and freshly fitted ARIMA/SARIMA. The latter use screened univariate histories with hourly gaps preserved. Validation covers 11–24 November; testing covers 25 November–8 December. One final configuration is selected by validation MAE and supplies both concentration and category forecasts.

```bash
python scripts/run_updated_experiments.py --workers 12
python scripts/analyze_updated_results.py
python scripts/build_updated_report.py
```

Updated numerical artifacts are in `results/updated/`; per-job resumable caches are ignored by Git. A manifest rejects incompatible cached runs. The commands below and root-level `results/` describe the original experiment and remain available for historical reproduction. `reports/final_report.tex` is an earlier draft; `docs/main.tex` is authoritative.

The executed [final-results notebook](notebooks/Updated_Final_Results.ipynb) displays the refreshed forecasts, complete comparison, coverage, failure audit and figures. See [report build instructions](docs/README.md) for PDF compilation.

## Setup

Use Python 3.11 or newer; validation uses Python 3.12. Run these commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For the original recorded numerical dependency versions, install `requirements/reproduction.txt` alongside the package:

```bash
python -m pip install -r requirements/reproduction.txt -e '.[dev]'
```

`.env.example` documents the optional `API_KEY` setting. Keep local credentials in `.env`, which Git ignores. The offline experiments do not read this key or require network access. There is no live data collection client in this project.

## Run

Regenerate tables, figures, and the report from the supplied predictions without fitting models:

```bash
hanoi-pm25 analyze
```

Resume the supplied completed fits and assemble their predictions:

```bash
hanoi-pm25 run --workers 6
```

Refit into a separate output directory to preserve the supplied reference results:

```bash
hanoi-pm25 run --output-dir outputs/refit --workers 6
hanoi-pm25 analyze --output-dir outputs/refit
```

Refitting all models can take substantial time. `run` resumes matching cached jobs by default; `--no-resume` refits all jobs under the same protocol. When changing data, dates, or model settings, use a fresh output directory. Cache manifests reject mismatched configurations.

`python -m hanoi_pm25` exposes the same commands. Compatibility wrappers are available as `python scripts/run_all.py` and `python scripts/analyze_results.py`. All relative CLI paths are resolved from the working directory; use `--data`, `--predictions`, and `--fit-status` for alternate input locations.

To use Jupyter, select the environment created above and open `notebooks/IntroDS_Group3_18_pipelines.ipynb`. Keep `USE_SAVED_RESULTS=True` for saved predictions. The notebook retains the supplied executed outputs and now imports the package instead of generating duplicate Python modules. On Colab, clone or extract the complete repository and install its requirements first.

## Repository layout

```text
src/hanoi_pm25/    Model engine, analysis, and CLI
data/raw/         Original hourly station/weather snapshot
notebooks/        Executed project notebook
results/          Reference predictions, metrics, tables, figures, and report
cache/            Reference per-job predictions, fit logs, and run manifest
scripts/          Run wrappers and scientific verification checks
tests/            Automated protocol boundary checks
requirements/     Original recorded reproduction dependencies
docs/             Methodology, data notes, and migration record
.github/workflows/ Continuous integration
```

Reference data, results, and completed caches are deliberately versioned so a checkout can reproduce the analysis offline. New runs belong under ignored `outputs/`. This is a source checkout workflow: Python wheels contain the code; the dataset and notebook remain in the repository.

## Validation

```bash
python -m unittest discover -s tests -v
python scripts/verify_results.py
python scripts/check_protocol.py
```

Checks cover moving calendar anchors, leap dates, strict historical target cutoffs, future-data leakage, actual ARIMA/SARIMA execution, consistent saved targets, 18 pipelines / 90 combinations / 270 test horizon rows, and notebook validity. CI runs these checks plus analysis into a temporary output directory.

## Study scope

Validation covers 11–24 November 2026 and rolling testing covers 25 November–8 December 2026. Forecasts are evaluated at stations 4946812 and 6123215 on 111, 112 and 111 cases at one, two and three hours; eligible training observations are pooled across six stations. Models refit daily and forecast at 01:00, 07:00, 13:00 and 19:00 local time.

See [methodology](docs/methodology.md), [data notes](data/README.md), and [migration notes](docs/repository-structure.md). No license has been assigned; confirm project and upstream data permissions before redistribution.
