"""Commands for refitting experiments and analyzing saved predictions."""

import argparse
import os
from pathlib import Path

DEFAULT_DATA = Path("data/raw/hanoi_station_history_for_experiments.csv")


def positive_int(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "analyze"):
        command = sub.add_parser(name)
        command.add_argument("--data", type=Path, default=DEFAULT_DATA)
        command.add_argument("--output-dir", type=Path, default=Path("."),
                             help="directory containing results/ and cache/")
        if name == "run":
            command.add_argument("--workers", type=positive_int, default=6)
            command.add_argument("--no-resume", action="store_true",
                                 help="refit all jobs with the same protocol")
        else:
            command.add_argument("--predictions", type=Path)
            command.add_argument("--fit-status", type=Path)
    args = parser.parse_args(argv)
    if not args.data.is_file():
        parser.error(f"Source CSV not found: {args.data}")
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    os.environ.setdefault("MPLBACKEND", "Agg")
    from . import engine as e

    if args.command == "run":
        e.run_experiments(args.data, args.output_dir, args.workers, not args.no_resume)
        return
    import pandas as pd
    from . import analysis as a

    source = args.predictions or args.output_dir / "results/predictions.csv"
    status = args.fit_status or args.output_dir / "results/fit_status.csv"
    for path in (source, status):
        if not path.is_file():
            parser.error(f"Saved artifact not found: {path}")
    e.ROOT = args.output_dir.resolve()
    raw = e.load_data(args.data)
    pred = pd.read_csv(source, dtype={"station": str})
    pred["origin"] = pd.to_datetime(pred.origin, utc=True).dt.tz_convert(e.TZ)
    logs = pd.read_csv(status)
    result = a.evaluate(pred)
    diag = a.diagnostics(raw)
    a.visualize(raw, result, diag)
    a.report(result, diag, logs)
    print(result["coverage"].drop(columns="missing_combinations").to_string(index=False))
    print(f"Report: {e.ROOT / 'results/report.md'}")
