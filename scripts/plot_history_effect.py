"""Plot shared-test regression MAE against the size of each training selection."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


metrics = pd.read_csv(ROOT / "results" / "metrics.csv")
mae = (
    metrics[(metrics.split == "test") & (metrics.task == "reg")]
    .groupby(["case", "model"])["mae"]
    .mean()
    .unstack()
)

# Same values as docs/tables/training_support.tex (stations 4946812, 6123215).
HOURS = {
    "W1M": (742, 709), "W3M": (2206, 2173), "W1Y": (8406, 8531),
    "W3Y": (11786, 8902), "M_DAY": (367, 272), "M_WEEK": (2560, 1982),
    "Y_DAY": (24, 24), "Y_WEEK": (151, 160), "Y_MONTH": (679, 508),
}
hours = pd.Series({case: sum(pair) / 2 for case, pair in HOURS.items()}).sort_values()

fig, ax = plt.subplots(figsize=(7.2, 4.0), dpi=220)
styles = {"XGBoost": "o-", "RF": "s-", "KNN": "^-", "ARIMA": "D--", "SARIMA": "v--"}
for model, style in styles.items():
    ax.plot(hours.values, mae.loc[hours.index, model], style, label=model, linewidth=1.2, markersize=4)
ax.set_xscale("log")
ax.set_xlabel("Observed training hours per forecast station (log scale)")
ax.set_ylabel("Mean test MAE, 1-3 h (µg/m³)")
# Labels are staggered where selections have similar sizes.
offsets = {"Y_DAY": 0, "Y_WEEK": 0, "M_DAY": 0, "Y_MONTH": 1, "W1M": 0,
           "W3M": 0, "M_WEEK": 1, "W1Y": 0, "W3Y": 1}
for case, x in hours.items():
    ax.annotate(case, (x, 0.02 + 0.055 * offsets[case]), xycoords=("data", "axes fraction"),
                ha="center", va="bottom", fontsize=6.5, color="0.35")
ax.set_ylim(5, 24)
ax.grid(alpha=0.25)
ax.legend(frameon=False, ncol=3, fontsize=8)
fig.tight_layout()
fig.savefig(ROOT / "docs" / "results" / "history_effect.png")
