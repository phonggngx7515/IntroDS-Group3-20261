"""Recompute HAZE/persistence paired absolute errors from stored forecasts."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "updated"
KEYS = ["split", "station", "origin", "horizon", "task"]


def main():
    forecasts = pd.read_csv(OUT / "predictions.csv", dtype={"station": str})
    baseline = pd.read_csv(OUT / "persistence_predictions.csv", dtype={"station": str})
    selected = forecasts.query("split=='test' and case=='W3M' and model=='Ensemble' and task=='reg'")
    reference = baseline.query("split=='test' and task=='reg'")
    paired = selected.merge(reference, on=KEYS, how="inner", validate="one_to_one", suffixes=("_haze", "_base"))
    if len(paired) != len(selected) or len(paired) != len(reference):
        raise ValueError("Forecasts and persistence do not cover the same eligible keys")
    if not np.allclose(paired.actual_haze, paired.actual_base, rtol=0, atol=1e-10):
        raise ValueError("Paired actual values differ")
    paired["haze_error"] = (paired.actual_haze - paired.prediction_haze).abs()
    paired["base_error"] = (paired.actual_base - paired.prediction_base).abs()
    for group, part in [("all", paired), *paired.groupby("horizon"), *paired.groupby("station")]:
        skill = 100 * (1 - part.haze_error.sum() / part.base_error.sum())
        print(f"{group}: n={len(part)}, HAZE MAE={part.haze_error.mean():.3f}, "
              f"persistence MAE={part.base_error.mean():.3f}, skill={skill:.1f}%")
    dates = pd.to_datetime(paired.origin, utc=True).dt.tz_convert("Asia/Ho_Chi_Minh").dt.date
    daily = paired.assign(day=dates).groupby("day")[["haze_error", "base_error"]].sum()
    rng = np.random.default_rng(42)
    draws = rng.integers(0, len(daily), size=(5000, len(daily)))
    skills = 1 - daily.haze_error.to_numpy()[draws].sum(axis=1) / daily.base_error.to_numpy()[draws].sum(axis=1)
    lo, hi = np.quantile(skills, [0.025, 0.975])
    print(f"paired daily bootstrap: days={len(daily)}, 95% interval=[{100*lo:.1f}%, {100*hi:.1f}%]")


if __name__ == "__main__":
    main()
