# Migration from the supplied folder

The contents of `hanoi_18_pipelines_complete/` now form the repository root:

| Supplied path | Repository path |
| --- | --- |
| `engine.py`, `analysis.py` | `src/hanoi_pm25/` |
| `run_all.py`, `analyze_results.py` | `scripts/`, backed by `hanoi-pm25` CLI |
| `checks.py`, `verify_results.py` | `scripts/check_protocol.py`, `scripts/verify_results.py` |
| Source CSV | `data/raw/` |
| Notebook | `notebooks/` |
| `results/`, `cache/` | Root `results/`, `cache/` |
| `requirements.txt` | `requirements/reproduction.txt` |
| `README.md` | `docs/original-package.md` (historical instructions) |

The source data, reference results, and completed caches were moved without modification. Model logic and numerical settings are preserved. Package-relative imports and parent-directory creation support the new layout and alternate output directories. The notebook imports shared code and finds the checkout root; its recorded outputs remain available. Its old standalone ZIP-upload loader has been replaced by the checkout workflow.

The original README is retained as historical context. Follow the root README for current commands and paths. No Git commit, remote, publication, or license was created by this migration.
