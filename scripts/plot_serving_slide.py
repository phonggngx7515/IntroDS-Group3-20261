"""Slide-friendly comparison of online latency and model storage."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).resolve().parents[1] / "docs" / "results" / "serving_slide"
models = ["XGBoost", "Random Forest", "KNN", "SS-BP*", "PM2.5-GNN*", "HAZE*"]
# GNN values are increments above HAZE in the published-method benchmark.
values = [[120.6, 138.9, 123.4, 1276.79, 57.70 + 2.46, 57.70],
          [5.4, 25.3, 8.8, 0.02, 31.63 + 0.09, 31.63]]
titles = ["ONLINE\nMedian end-to-end (ms)",
          "STORAGE\nModel size (MB)"]
limits = [(1, 3500), (.01, 80)]
ticks = [[1, 10, 100, 1000], [.01, .1, 1, 10]]
fig, axes = plt.subplots(1, 2, figsize=(12, 6.2), gridspec_kw={"wspace": .32})
fig.patch.set_facecolor("white")
y = np.arange(len(models))
colors = ["#94b6cf"] * 5 + ["#0869a4"]
for j, ax in enumerate(axes):
    ax.set_xscale("log")
    ax.barh(y, np.array(values[j]) - limits[j][0], left=limits[j][0], color=colors, height=.54)
    for i, v in enumerate(values[j]):
        label = f"{v:,.2f}" if i in (3, 4, 5) else f"{v:.1f}"
        ax.text(v * 1.18, i, label, va="center", ha="left",
                fontsize=12, fontweight="bold", color="#12324e")
    ax.set_title(titles[j], loc="left", fontsize=12.5, fontweight="bold",
                 color="#12324e", linespacing=1.55, pad=16)
    ax.set_yticks(y, models if j == 0 else [""]*len(models), fontsize=12,
                  fontweight="bold", color="#153450")
    ax.invert_yaxis()
    ax.set_xlim(*limits[j])
    ax.set_xticks(ticks[j])
    ax.set_xticklabels(["1", "10", "100", "1,000"] if j == 0 else ["0.01", "0.1", "1", "10"])
    ax.minorticks_off()
    ax.tick_params(axis="both", length=0, pad=8, colors="#617688", labelsize=10)
    if j == 0:
        for label in ax.get_yticklabels(): label.set_color("#153450")
    ax.xaxis.grid(True, color="#e4ebf0")
    ax.set_axisbelow(True)
    for spine in ax.spines.values(): spine.set_visible(False)
fig.suptitle("Serving cost across forecasting models", x=.08, y=.98,
             ha="left", fontsize=20, color="#12324e", fontweight="bold")
fig.text(.08, .025, "Logarithmic scales. *Separate benchmark: update schedules and measurements differ.",
         fontsize=9.5, color="#617688")
fig.subplots_adjust(left=.18, right=.97, top=.74, bottom=.15)
fig.savefig(out.with_suffix(".png"), dpi=240, bbox_inches="tight", facecolor="white")
fig.savefig(out.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
