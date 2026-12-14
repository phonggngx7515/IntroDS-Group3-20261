# Data snapshot

`raw/hanoi_station_history_for_experiments.csv` is the unchanged source supplied with `hanoi_18_pipelines_complete`. It contains hourly OpenAQ PM2.5 observations and Open-Meteo weather through 9 December 2026, according to the source package. This repository does not reconstruct the collection process.

The source SHA-256 is `41701a2c79c4a7cc76284a83a11ddc5db2a1de985ff041a1f683c063aaeea2ba`; the experiment manifest in `results/metadata.json` records it alongside the protocol. Station identifiers are strings and timestamps are interpreted in `Asia/Ho_Chi_Minh`.

Forecast stations are `4946812` (identified as Nhân Chính in the project) and `6123215`. The source CSV contains station IDs but does not establish station names or ward coverage. Machine learning training pools eligible observations from all six stations. No station has three complete years. Missing hours stay on the hourly grid; negative/nonfinite PM2.5 values are treated as missing by the loader. Features and labels are rebuilt from the snapshot at runtime.

Keep the source unchanged. To use another snapshot, pass `--data /path/to/file.csv` with a fresh `--output-dir`. The runtime requires station/time/PM2.5 fields and accepts absent weather fields as missing. Provider publication latency and weather forecast vintages were not reconstructed.

Provider attribution is preserved from the supplied project. No upstream licensing terms are bundled here.
