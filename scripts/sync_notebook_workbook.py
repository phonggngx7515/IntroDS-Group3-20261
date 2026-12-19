"""Build workbook-backed report tables without overwriting the source workbook.

The workbook has inconsistent model labels across sheets. The user-designated
So_sanh_W3M sheet is the authority for the main comparison. Other calendar
rows are retained from the existing report and explicitly marked as historical.
"""
from pathlib import Path
import csv
import re
import sys

from openpyxl import load_workbook
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_report_tables as latex


def main():
    wb = load_workbook(ROOT / "ket_qua_notebook.xlsx", data_only=True, read_only=True)
    mae, f1 = wb["01_cell12"], wb["02_cell12"]
    data = {}
    for sheet, key in [(mae, "mae"), (f1, "f1")]:
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if row[0] == "W3M" and row[2] in ("Ensemble", "XGBoost", "Random Forest", "KNN"):
                data.setdefault(row[2], {})[key] = [float(row[i]) for i in (7, 8, 9, 10)]
                data[row[2]]["val_" + key] = [float(row[i]) for i in (3, 4, 5, 6)]
    assert set(data) == {"Ensemble", "XGBoost", "Random Forest", "KNN"}
    assert abs(sum(data["Ensemble"]["mae"][:3]) / 3 - data["Ensemble"]["mae"][3]) < .001
    assert abs(sum(data["XGBoost"]["mae"][:3]) / 3 - data["XGBoost"]["mae"][3]) < .001
    # User-designated So_sanh_W3M is the authority for the headline comparison.
    # Its labels differ from the detailed sheets; do not mix their model scores.
    comparison = wb["So_sanh_W3M"]
    seen = set()
    for row in comparison.iter_rows(min_row=2, values_only=True):
        metric, label, horizon, value = row[:4]
        if label in ("HAZE", "XGBoost", "RF", "KNN") and metric in ("MAE", "Macro-F1"):
            name = {"HAZE": "Ensemble", "RF": "Random Forest"}.get(label, label)
            key = "mae" if metric == "MAE" else "f1"
            assert 1 <= int(horizon) <= 3
            assert (name, key, int(horizon)) not in seen
            seen.add((name, key, int(horizon)))
            data[name][key][int(horizon) - 1] = float(value)
    assert len(seen) == 4 * 2 * 3, "Incomplete comparison sheet; refusing to mix results."
    for record in data.values():
        for key in ("mae", "f1"):
            record[key][3] = sum(record[key][:3]) / 3
    # Restore horizon-level original-pipeline baseline scores; their means must
    # agree with the saved notebook summary before they can be combined.
    with (ROOT / "results" / "available_metrics.csv").open(encoding="utf-8", newline="") as f:
        metrics = list(csv.DictReader(f))
    for name, mae_cell, f1_cell in (("ARIMA", "F2", "F2"), ("SARIMA", "I2", "I2")):
        baseline = {}
        for task, key, column in (("reg", "mae", "mae"), ("class", "f1", "macro_f1")):
            selected = [r for r in metrics if r["split"] == "test" and r["case"] == "W3M"
                        and r["model"] == name and r["task"] == task]
            assert {int(r["horizon"]) for r in selected} == {1, 2, 3} and len(selected) == 3
            values = [float(r[column]) for r in sorted(selected, key=lambda r: int(r["horizon"]))]
            baseline[key] = values + [sum(values) / 3]
        assert abs(baseline["mae"][3] - float(wb["03_cell13"][mae_cell].value)) < .001
        assert abs(baseline["f1"][3] - float(wb["04_cell13"][f1_cell].value)) < .001
        data[name] = baseline
    scores = [data[name]["mae"][:4] + data[name]["f1"][:4] for name in data]
    best = [min(r[j] for r in scores) if j < 4 else max(r[j] for r in scores) for j in range(8)]
    rows = []
    for name in ("ARIMA", "SARIMA", "Random Forest", "XGBoost", "KNN", "Ensemble"):
        values = data[name]["mae"][:4] + data[name]["f1"][:4]
        formatted = []
        for i, v in enumerate(values):
            q = f"{v:.3f}"
            formatted.append(r"\textbf{" + q + "}" if q == f"{best[i]:.3f}" else q)
        rows.append([{"Ensemble": "HAZE (workbook)", "Random Forest": "RF"}.get(name, name), *formatted, "--"])
    # These are the separate three-seed matched-case results from the two
    # comparison PDFs. They are retained as a distinct group, not mixed with
    # the workbook's case set or observed-class F1 definition.
    matched = [
        ["Persistence", "6.640", "10.527", "11.918", "--", "0.938", "0.757", "0.682", "0.788"],
        ["SS-BP", "10.111", "13.124", "13.958", "--", "0.879", "0.740", "0.590", "0.740"],
        ["PM2.5-GNN", "7.098", "11.266", "12.573", "--", "0.930", "0.820", "0.683", "0.811"],
        ["HAZE (matched)", r"\textbf{5.497}", r"\textbf{8.784}", r"\textbf{9.691}", "--",
         r"\textbf{0.949}", r"\textbf{0.858}", r"\textbf{0.788}", r"\textbf{0.863}"],
    ]
    original = [r[:-1] for r in rows]  # drop the trailing placeholder
    latex.OUT = ROOT / "docs" / "tables"
    latex.table("updated_final", ["Method", "1h", "2h", "3h", "Mean", "1h", "2h", "3h", "Mean"], original,
                r"Test MAE and observed-class Macro-F1 by forecast horizon (original results). Bold marks the best value in each column.",
                "tab:updated-final", align="lrrrrrrrr", tidy=True, break_after=(5,),
                group_header=r" & \multicolumn{4}{c}{\textbf{MAE (\unit{})}} & \multicolumn{4}{c}{\textbf{Macro-F1}} \\" + "\n" + r"\cmidrule(lr){2-5}\cmidrule(l){6-9}")
    # Matched comparison: only metrics available for every method
    # (horizon MAE, horizon Macro-F1 and pooled Macro-F1).
    matched_rows = [[m[0], m[1], m[2], m[3], m[5], m[6], m[7], m[8]] for m in matched]
    latex.table("updated_matched", ["Method", "1h", "2h", "3h", "1h", "2h", "3h", "Pooled"], matched_rows,
                r"Matched-case comparison with published methods: test MAE and fixed-five-class Macro-F1. Only metrics reported for every method are shown. Bold marks the best value in each column.",
                "tab:updated-matched", align="lrrrrrrr", tidy=True, break_after=(3,),
                group_header=r" & \multicolumn{3}{c}{\textbf{MAE (\unit{})}} & \multicolumn{4}{c}{\textbf{Macro-F1}} \\" + "\n" + r"\cmidrule(lr){2-4}\cmidrule(l){5-8}")

    historical = wb["03_cell13"]
    historical_f1 = wb["04_cell13"]
    # These two scores are explicitly labelled as original, saved baselines.
    latex.table("notebook_legacy_baselines", ["Original baseline", r"Mean MAE (\unit{})", "Mean Macro-F1"],
                [["ARIMA", f"{historical['F2'].value:.3f}", f"{historical_f1['F2'].value:.3f}"],
                 ["SARIMA", f"{historical['I2'].value:.3f}", f"{historical_f1['I2'].value:.3f}"]],
                "Previously saved time-series baseline results from notebook cell 13, averaged over horizons. They use the original pipeline; horizon-specific results and case counts are not included in the workbook.",
                "tab:notebook-legacy", align="lrr", tidy=True)

    table = latex.OUT / "updated_ablation.tex"
    old = table.read_text(encoding="utf-8")
    old = re.sub(r"\\caption\{.*?\}\\label\{tab:updated-ablation\}",
                 lambda _: (r"\caption{Historical values for eight alternative calendars are retained from the previous report. "
                            r"The HAZE row is from the newer workbook's So\_sanh\_W3M sheet. The runs and case sets have not been reconciled, "
                            r"so the rows should not be ranked against each other. MAE is in \unit{}; Macro-F1 is computed over observed classes. "
                            r"Training-row counts are retained from the earlier report.}\label{tab:updated-ablation}"), old, count=1, flags=re.S)
    old = re.sub(r"\\textbf\{([0-9]+\.[0-9]+)\}", r"\1", old)
    haze_row = "HAZE & 7,288 & " + " & ".join(f"{v:.3f}" for v in data["Ensemble"]["mae"] + data["Ensemble"]["f1"]) + r" \\"
    old, n = re.subn(r"(?m)^HAZE\s*&.*?\\\\\s*$", lambda _: haze_row, old)
    assert n == 1
    table.write_text(old, encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for name, color in [("XGBoost", "#1171a4"), ("Random Forest", "#f28e2b"),
                        ("KNN", "#8e6ba6"), ("Ensemble", "#16824b")]:
        label = {"Ensemble": "HAZE", "Random Forest": "RF"}.get(name, name)
        axes[0].plot([1, 2, 3], data[name]["mae"][:3], marker="o", label=label, color=color)
        axes[1].plot([1, 2, 3], data[name]["f1"][:3], marker="o", label=label, color=color)
    for ax, ylabel in zip(axes, ["MAE (µg/m³)", "Macro-F1"]):
        ax.set(xlabel="Forecast horizon (hours)", ylabel=ylabel, xticks=[1, 2, 3])
        ax.grid(alpha=.25)
    axes[0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "results" / "notebook_model_comparison.png", dpi=180)
    plt.close(fig)
    print("Workbook-backed tables and comparison chart refreshed.")


if __name__ == "__main__":
    main()
