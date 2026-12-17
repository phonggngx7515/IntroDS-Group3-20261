"""Visualize reported calendar ablation scores and training-row counts."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).resolve().parents[1] / "docs" / "results" / "ablation_slide"
names = ["W1M", "W1Y", "W3Y", "M_DAY", "M_WEEK", "Y_DAY", "Y_WEEK", "Y_MONTH", "HAZE (W3M)"]
mae = [8.701, 8.680, 8.787, 9.249, 9.176, 9.199, 9.203, 8.629, 8.317]
rows = [2487, 33611, 63393, 1854, 13749, 119, 842, 3989, 7288]
y = np.arange(len(names))
colors = ["#9dbbd1"] * 8 + ["#0869a4"]
fig, axes = plt.subplots(1, 2, figsize=(12, 6.8), gridspec_kw={"wspace": .25})
fig.patch.set_facecolor("white")
for j, (ax, vals, title, limit, ticks) in enumerate(zip(
        axes, [mae, rows], ["MEAN MAE  (µg/m³) ↓", "TRAINING ROWS"],
        [10.9, 76000], [[0, 3, 6, 9], [0, 20000, 40000, 60000]])):
    ax.barh(y, vals, height=.66, color=colors)
    for i, val in enumerate(vals):
        text = f"{val:.3f}" if j == 0 else f"{val:,}"
        ax.text(val + limit*.018, i, text, va="center", fontsize=10.5,
                fontweight="bold" if i == 8 else "normal", color="#153450")
    ax.set_yticks(y, names if j == 0 else [""] * len(y), fontsize=11, color="#153450")
    ax.invert_yaxis()
    ax.set_xlim(0, limit)
    ax.set_xticks(ticks)
    if j == 1: ax.set_xticklabels(["0", "20k", "40k", "60k"])
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#153450", pad=18)
    ax.tick_params(axis="both", length=0, pad=7, labelcolor="#617688")
    ax.xaxis.grid(True, color="#e4ebf0")
    ax.set_axisbelow(True)
    for spine in ax.spines.values(): spine.set_visible(False)
fig.suptitle("Training history: accuracy and sample size", x=.13, y=.97,
             ha="left", fontsize=20, color="#12324e", fontweight="bold")
fig.text(.13, .025, "HAZE uses the updated workbook; other calendars use earlier results. Training rows: first test cutoff.",
         fontsize=8.7, color="#617688")
fig.subplots_adjust(left=.19, right=.96, top=.82, bottom=.14)
fig.savefig(out.with_suffix(".png"), dpi=240, bbox_inches="tight", facecolor="white")
fig.savefig(out.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
