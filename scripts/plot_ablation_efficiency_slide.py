"""Plot reported calendar-ablation system costs for a presentation slide."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path(__file__).resolve().parents[1] / "docs" / "results" / "ablation_efficiency_slide"
names = ["W1M", "W1Y", "W3Y", "M_DAY", "M_WEEK", "Y_DAY", "Y_WEEK", "Y_MONTH", "HAZE (W3M)"]
time = [250, 818, 1362, 216, 481, 65, 170, 266, 373]
size = [17.2, 35.0, 22.4, 11.5, 12.9, 3.4, 9.9, 15.3, 30.7]
y = np.arange(len(names))
colors = ["#9dbbd1"] * 8 + ["#0869a4"]
fig, axes = plt.subplots(1, 2, figsize=(12, 6.8), gridspec_kw={"wspace": .25})
fig.patch.set_facecolor("white")
for j, (ax, vals, title, limit, ticks) in enumerate(zip(
        axes, [time, size], ["WALK-FORWARD TIME  (s)", "MODEL STORAGE  (MB)"],
        [1650, 42], [[0, 500, 1000, 1500], [0, 10, 20, 30, 40]])):
    ax.barh(y, vals, height=.66, color=colors)
    for i, val in enumerate(vals):
        text = f"{val:,}" if j == 0 else f"{val:.1f}"
        ax.text(val + limit*.018, i, text, va="center", fontsize=10.5,
                fontweight="bold" if i == 8 else "normal", color="#153450")
    ax.set_yticks(y, names if j == 0 else [""] * len(y), fontsize=11)
    ax.invert_yaxis()
    ax.set_xlim(0, limit)
    ax.set_xticks(ticks)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#153450", pad=18)
    ax.tick_params(axis="both", length=0, pad=7, labelcolor="#617688")
    ax.xaxis.grid(True, color="#e4ebf0")
    ax.set_axisbelow(True)
    for spine in ax.spines.values(): spine.set_visible(False)
fig.suptitle("System efficiency across training calendars", x=.13, y=.97,
             ha="left", fontsize=20, color="#12324e", fontweight="bold")
fig.text(.13, .025, "Walk-forward time covers refitting and prediction for four ML methods over 28 days.",
         fontsize=9.5, color="#617688")
fig.subplots_adjust(left=.19, right=.96, top=.82, bottom=.14)
fig.savefig(out.with_suffix(".png"), dpi=240, bbox_inches="tight", facecolor="white")
fig.savefig(out.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
