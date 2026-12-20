"""Render the calendar ablation table as a slide, using the report table's values."""
from pathlib import Path
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]
tex = (root / "docs" / "tables" / "updated_ablation.tex").read_text(encoding="utf-8")
rows = [line.rstrip(" \\").replace(r"\_", "_").split(" & ")
        for line in tex.splitlines() if re.match(r"(W|M\\_|Y\\_|HAZE)", line)]
assert len(rows) == 9 and all(len(r) == 10 for r in rows)
# Columns 2-5 are MAE (lower is better); columns 6-9 are Macro-F1 (higher is better).
best = {j: (min if j < 6 else max)(float(r[j]) for r in rows) for j in range(2, 10)}
x = [.04, .228, .31, .39, .47, .56, .67, .75, .83, .92]
navy, grey = "#12324e", "#617688"
fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 1), ylim=(0, 1))
ax.axis("off")


def text(j, y, s, **kw):
    ax.text(x[j], y, s, ha="left" if j == 0 else "center", va="center", color=navy, **kw)


def rule(y, lw=.8, color="#d5dee6", left=.03, right=.97):
    ax.plot([left, right], [y, y], lw=lw, color=color)


rule(.955, 1.8, navy)
ax.text((x[2] + x[5]) / 2, .92, "MAE (µg/m³) ↓", ha="center", va="center", color=navy, fontsize=14, fontweight="bold")
ax.text((x[6] + x[9]) / 2, .92, "Macro-F1 ↑", ha="center", va="center", color=navy, fontsize=14, fontweight="bold")
rule(.892, left=.27, right=.51)
rule(.892, left=.63, right=.96)
heads = ["Training selection", "Training\nrows", "1h", "2h", "3h", "Mean", "1h", "2h", "3h", "Mean"]
for j, head in enumerate(heads):
    text(j, .855, head, fontsize=13, fontweight="bold")
rule(.815, 1.2, navy)
ys = [.775, .715, .655, .585, .525, .455, .395, .335, .26]
for y, row in zip(ys, rows):
    haze = row[0] == "HAZE"
    if haze:
        ax.add_patch(plt.Rectangle((.03, y - .032), .94, .064, color="#e3f0f8", zorder=0))
    for j, cell in enumerate(row):
        bold = haze and j == 0 or j in best and float(cell) == best[j]
        text(j, y, cell, fontsize=14, fontweight="bold" if bold else "normal")
for y in (.62, .49, .298):
    rule(y)
rule(.215, 1.8, navy)
ax.text(.5, .12, "RECENT RELEVANCE MATTERED MORE THAN HISTORICAL VOLUME.", ha="center",
        color=navy, fontsize=19, fontweight="bold")
ax.text(.5, .055, "Bold: best in column.",
        ha="center", color=grey, fontsize=10)
for ext in ("png", "pdf"):
    fig.savefig(root / "docs" / "results" / f"ablation_table_slide.{ext}", dpi=200)

# Second slide: the same layout for classification only.
fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 1), ylim=(0, 1))
ax.axis("off")
x = [.05, .30, .46, .60, .74, .89]
rule(.945, 1.8, navy)
for j, head in enumerate(["Training selection", "Training\nrows", "F1 1h ↑", "F1 2h ↑", "F1 3h ↑", "Mean F1 ↑"]):
    text(j, .875, head, fontsize=15, fontweight="bold")
rule(.815, 1.2, navy)
for y, row in zip(ys, rows):
    haze = row[0] == "HAZE"
    if haze:
        ax.add_patch(plt.Rectangle((.03, y - .032), .94, .064, color="#e3f0f8", zorder=0))
    for j, (k, cell) in enumerate(zip([0, 1, 6, 7, 8, 9], [row[i] for i in (0, 1, 6, 7, 8, 9)])):
        bold = haze and k == 0 or k in best and float(cell) == best[k]
        text(j, y, cell, fontsize=15, fontweight="bold" if bold else "normal")
for y in (.62, .49, .298):
    rule(y)
rule(.215, 1.8, navy)
ax.text(.5, .12, "THE THREE-MONTH WINDOW GAVE THE HIGHEST MEAN MACRO-F1.", ha="center",
        color=navy, fontsize=19, fontweight="bold")
ax.text(.5, .055, "Bold: best in column.",
        ha="center", color=grey, fontsize=10)
for ext in ("png", "pdf"):
    fig.savefig(root / "docs" / "results" / f"ablation_f1_table_slide.{ext}", dpi=200)
