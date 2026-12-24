"""Build the matched Cairo forecast/observation dataset from cached inputs only.

Run from the repository root:
    python -m forecastcheck.pipeline.build
No network access. Raw files are only read. Output files are rewritten in full on every run.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import pandas as pd

from forecastcheck.analytics.metrics import add_horizon, common_sample
from forecastcheck.ingestion.load import load_observations, read_cached_run
from forecastcheck.matching.match import FORECAST_KEY, match, to_utc
from forecastcheck.validation.checks import (
    check_decision_files, check_forecasts, check_matched, check_observations, raise_if_any)

ROOT = Path(__file__).resolve().parents[3]
STATION_ID = "62366"
MODELS = ["ecmwf_ifs", "gfs_global"]
FIRST_RUN, LAST_RUN = "2026-04-02", "2026-12-12"  # daily 00 UTC
OBS_FILE = "data/raw/meteostat/cairo_62366_obs_20260402_20261215.csv"
RAW_DIR = "data/raw/open_meteo"
EXCLUSIONS = "configs/observation_exclusions.csv"
REVIEWED = "configs/observation_reviewed_kept.csv"
OUT_NAME = "matched_forecast_observations"

OBS_COLUMNS = ["valid_time_utc", "observed_temp_c", "observation_source", "observation_provider",
               "observation_model_filled", "observation_raw_file", "observation_retrieved_at_utc"]
OUTPUT_COLUMNS = [
    "station_id", "model_id", "run_init_time_utc", "valid_time_utc", "lead_hours", "horizon",
    "forecast_temp_c", "observed_temp_c", "error_c",
    "observation_source", "observation_provider", "observation_model_filled",
    "observation_raw_file", "observation_retrieved_at_utc",
    "grid_lat", "grid_lon", "grid_elevation_m", "forecast_raw_file", "forecast_retrieved_at_utc",
    "observation_excluded", "exclusion_reason", "observation_reviewed_kept", "in_common_sample"]


def raw_path(raw_dir: Path, model: str, run: pd.Timestamp) -> Path:
    return Path(raw_dir) / f"full_{model}_{run:%Y%m%dT%H%M}.json"


def _retrieved_at(path: Path):
    meta = path.with_suffix(".meta.json")  # fetch_run writes full_x.meta.json next to full_x.json
    if not meta.exists():
        return pd.NaT  # never invented
    return pd.to_datetime(json.loads(meta.read_text())["retrieved_at_utc"], utc=True)


def read_forecasts(raw_dir: Path, models: list[str], runs: pd.DatetimeIndex) -> pd.DataFrame:
    paths = {(m, r): raw_path(raw_dir, m, r) for m in models for r in runs}
    missing = [p.name for p in paths.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"{len(missing)} of {len(paths)} cached forecast file(s) missing in {raw_dir}; "
            f"first: {missing[:5]}. Nothing was downloaded.")
    frames = []
    for (model, run), path in paths.items():
        frame = read_cached_run(path, model, run)
        frame["forecast_retrieved_at_utc"] = _retrieved_at(path)
        frames.append(frame)
    f = pd.concat(frames, ignore_index=True).rename(columns={"raw_file": "forecast_raw_file"})
    for column in ["run_init_time_utc", "valid_time_utc"]:
        f[column] = to_utc(f[column])
    return f


def read_observations(path: Path) -> pd.DataFrame:
    o = load_observations(path)
    o["valid_time_utc"] = to_utc(o["valid_time_utc"])
    return o


def _read_decisions(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["valid_time_utc"], dtype={"station_id": str})


def build_dataset(raw_dir: Path, observation_path: Path, exclusions_path: Path,
                  reviewed_path: Path, runs: pd.DatetimeIndex, models: list[str] = MODELS,
                  station_id: str = STATION_ID) -> tuple[pd.DataFrame, dict]:
    forecasts = read_forecasts(raw_dir, models, runs)
    obs = read_observations(observation_path)
    exclusions, reviewed = _read_decisions(exclusions_path), _read_decisions(reviewed_path)

    problems = (check_forecasts(forecasts, models, runs) + check_observations(obs)
                + check_decision_files(obs, exclusions, reviewed, station_id))
    raise_if_any(problems)

    matched = match(forecasts, obs[OBS_COLUMNS])
    rows_read = len(matched)
    out = add_horizon(matched)  # keeps leads 1-72 only
    out = out.drop(columns=["lead_window", "is_initialization_hour"])
    out["station_id"] = station_id

    excluded = exclusions.set_index("valid_time_utc")["reason"]
    out["observation_excluded"] = out["valid_time_utc"].isin(excluded.index)
    out["exclusion_reason"] = out["valid_time_utc"].map(excluded)
    out["observation_reviewed_kept"] = out["valid_time_utc"].isin(reviewed["valid_time_utc"])

    eligible = out[~out["observation_excluded"]]
    keep = common_sample(eligible).set_index(FORECAST_KEY).index
    out["in_common_sample"] = out.set_index(FORECAST_KEY).index.isin(keep)

    out = out.sort_values(FORECAST_KEY).reset_index(drop=True)[OUTPUT_COLUMNS]
    raise_if_any(check_matched(out))

    in_sample = out[out["in_common_sample"]]
    all_null = (out.groupby(["model_id", "run_init_time_utc"])["forecast_temp_c"]
                .apply(lambda s: s.isna().all()))
    summary = {
        "station_id": station_id, "models": models,
        "runs": {"first": str(runs.min()), "last": str(runs.max()), "expected": len(runs)},
        "forecast_files_read": len(models) * len(runs),
        "forecast_rows_read": rows_read,
        "rows_dropped_lead_0": int((matched["lead_hours"] == 0).sum()),
        "rows_dropped_lead_over_72": int((matched["lead_hours"] > 72).sum()),
        "rows_output": len(out),
        "rows_with_observation": int(out["observed_temp_c"].notna().sum()),
        "rows_missing_observation": int(out["observed_temp_c"].isna().sum()),
        "rows_excluded_observation": int(out["observation_excluded"].sum()),
        "rows_reviewed_kept": int(out["observation_reviewed_kept"].sum()),
        "common_sample_rows_per_model": {k: int(v) for k, v in
                                         in_sample.groupby("model_id").size().items()},
        "all_null_forecast_runs": [f"{m} {t:%Y-%m-%d}" for (m, t), v in all_null.items() if v],
        "observation_rows": len(obs),
        "observation_first": str(obs["valid_time_utc"].min()),
        "observation_last": str(obs["valid_time_utc"].max()),
        "observation_file_sha256": hashlib.sha256(Path(observation_path).read_bytes()).hexdigest(),
    }
    return out, summary


def _replace(tmp: Path, final: Path) -> None:
    os.replace(tmp, final)


def write_outputs(df: pd.DataFrame, summary: dict, out_dir: Path) -> list[Path]:
    """Rewrite all outputs in full (temp file, then rename), so a rerun never appends."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    targets = [out_dir / f"{OUT_NAME}.csv", out_dir / f"{OUT_NAME}.parquet",
               out_dir / "pipeline_summary.json"]
    tmps = [t.with_name(t.name + ".tmp") for t in targets]
    df.to_csv(tmps[0], index=False, date_format="%Y-%m-%d %H:%M:%S")
    df.to_parquet(tmps[1], index=False)
    tmps[2].write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    for tmp, final in zip(tmps, targets):
        _replace(tmp, final)
    return targets


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--first-run", default=FIRST_RUN)
    parser.add_argument("--last-run", default=LAST_RUN)
    args = parser.parse_args(argv)
    root = args.root
    runs = pd.date_range(args.first_run, args.last_run, freq="D")
    df, summary = build_dataset(root / RAW_DIR, root / OBS_FILE, root / EXCLUSIONS,
                                root / REVIEWED, runs)
    for path in write_outputs(df, summary, root / "data/processed"):
        print("wrote", path.relative_to(root))
    for key in ["forecast_files_read", "rows_output", "rows_with_observation",
                "rows_missing_observation", "rows_excluded_observation", "rows_reviewed_kept",
                "common_sample_rows_per_model", "all_null_forecast_runs"]:
        print(f"{key}: {summary[key]}")


if __name__ == "__main__":
    main()
