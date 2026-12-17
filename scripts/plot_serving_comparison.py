"""Visualize the serving measurements displayed in the report table."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize

ROOT = Path(__file__).resolve().parents[1]
models = ["XGBoost", "RF", "KNN", "HAZE"]
rows = [
    ("Feature building", "ms", [110.5, 110.5, 110.5, 110.5]),
    ("Preprocessing", "ms", [7.7, 7.6, 7.8, 7.7]),
    ("Model inference", "ms", [1.3, 19.6, 3.9, 21.8]),
    ("Category step", "ms", [0.9, 1.0, 1.1, 1.1]),
    ("End-to-end p50", "ms", [120.6, 138.9, 123.4, 141.2]),
    ("End-to-end p95", "ms", [127.2, 146.6, 130.9, 148.4]),
    ("End-to-end p99", "ms", [140.9, 158.3, 142.8, 165.3]),
    ("Stored models", "MB", [5.4, 25.3, 8.8, 30.7]),
    ("Cold start", "ms", [32.8, 46.7, 13.4, 74.5]),
    ("Requests per second per core", "req/s", [8.2, 7.2, 8.0, 7.0]),
]

data = np.array([row[2] for row in rows])
# Each row has a different scale; identical values receive identical color.
scaled = np.empty_like(data)
for i, values in enumerate(data):
    span = np.ptp(values)
    scaled[i] = 0.36 if span == 0 else 0.13 + 0.72 * (values - values.min()) / span

fig, ax = plt.subplots(figsize=(10.8, 7.2), layout="constrained")
fig.patch.set_facecolor("white")
ax.imshow(scaled, cmap="Blues", norm=Normalize(0, 1), aspect="auto")
ax.set_xticks(range(4), models, fontsize=12, fontweight="bold")
ax.tick_params(top=True, labeltop=True, bottom=False, labelbottom=False, length=0, pad=12)
ax.set_yticks(range(len(rows)), [f"{name}  ({unit})" for name, unit, _ in rows], fontsize=11)
for i in range(len(rows)):
    for j in range(4):
        ax.text(j, i, f"{data[i, j]:.1f}", ha="center", va="center", fontsize=12,
                color="white" if scaled[i, j] > .6 else "#17324d", fontweight="semibold")
ax.set_xticks(np.arange(-.5, 4, 1), minor=True)
ax.set_yticks(np.arange(-.5, len(rows), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=3)
ax.tick_params(which="minor", length=0)
for y in (3.5, 6.5):
    ax.axhline(y, color="#55718a", linewidth=1.5)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_title("Serving performance across models", loc="left", fontsize=19,
             fontweight="bold", color="#17324d", pad=36)
ax.text(0, -.08, "Color intensity is scaled within each metric; darker means a higher value.",
        transform=ax.transAxes, color="#536b80", fontsize=9, va="top")
out = ROOT / "docs" / "results" / "serving_comparison"
fig.savefig(out.with_suffix(".png"), dpi=240, bbox_inches="tight", facecolor="white")
fig.savefig(out.with_suffix(".pdf"), bbox_inches="tight", facecolor="white")
