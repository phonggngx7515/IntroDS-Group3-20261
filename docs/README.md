# Current final report

The authoritative source is `main.tex`; its compiled output is `main.pdf`.
The team's sections 1–4 are preserved. The abstract and sections 5–7 use the
refreshed results in `../results/updated/`. The methodology defines all nine
calendars and diagrams the final W3M/Ensemble system. The main results compare
all six models under W3M, and the calendar ablation holds the ensemble fixed.
The final configuration is selected by validation MAE and derives categories
from its concentration path. Full scores for all 54 configurations remain in
the electronic CSV results.

Regenerate the scientific results and report from the repository root:

```bash
python scripts/run_updated_experiments.py --workers 12
python scripts/analyze_updated_results.py
python scripts/build_updated_report.py
```

The parallel runner uses Linux `fork` multiprocessing, suitable for Linux/WSL,
Colab and Kaggle. Adjust the worker count to the available CPU and memory.
Per-job checkpoints are ignored by Git; published CSVs, manifest, environment,
selection and failure logs remain in `results/updated/`.

Compile from this directory with XeLaTeX, twice:

```bash
xelatex -interaction=nonstopmode -halt-on-error main.tex
xelatex -interaction=nonstopmode -halt-on-error main.tex
```

Times New Roman is preferred; Liberation Serif is the fallback used for the
verified local build, with TeX Gyre Termes available as a further fallback.
Preserve `assets/`, `tables/` and `results/` alongside the
source. The generated Overleaf archive places these folders next to a root
`main.tex`, so select `main.tex` and the XeLaTeX compiler after uploading it.

`../notebooks/Updated_Final_Results.ipynb` contains executed displays of the final
metrics, all-method comparisons, coverage, failure logs and updated figures.
Earlier drafts in `../reports/` and the original root-level results remain
historical references.
