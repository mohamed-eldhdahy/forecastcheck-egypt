import json

import numpy as np
import pandas as pd
import pytest

from forecastcheck.ingestion.load import read_cached_run
from forecastcheck.pipeline.build import (OUT_NAME, build_dataset, raw_path, write_outputs)
from forecastcheck.validation.checks import (
    DataValidationError, check_forecasts, check_matched)

MODELS = ["ecmwf_ifs", "gfs_global"]
RUNS = pd.date_range("2026-05-01", "2026-05-03", freq="D")
ZERO_HOUR = pd.Timestamp("2026-05-02 06:00")      # a real 0.0 C observation
MISSING_HOUR = pd.Timestamp("2026-05-02 07:00")   # no observation row at all
EXCLUDED_HOUR = pd.Timestamp("2026-05-02 08:00")  # documented bad value (3.0 C)
REVIEWED_HOUR = pd.Timestamp("2026-05-02 09:00")


def write_run(raw_dir, model, run, hours=96, with_meta=True, drop_hour=None, duplicate=False):
    times = list(pd.date_range(run, periods=hours, freq="h"))
    if drop_hour is not None:
        times.pop(drop_hour)
    if duplicate:
        times.append(times[-1])
    offset = 1.0 if model == "ecmwf_ifs" else 0.5
    data = {"latitude": 30.1, "longitude": 31.4, "elevation": 20.0,
            "hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in times],
                       "temperature_2m": [20.0 + offset] * len(times)}}
    path = raw_path(raw_dir, model, run)
    path.write_text(json.dumps(data))
    if with_meta:
        path.with_suffix(".meta.json").write_text(
            json.dumps({"url": "x", "retrieved_at_utc": "2026-12-01T10:00:00+00:00"}))
    return path


@pytest.fixture
def inputs(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    for m in MODELS:
        for r in RUNS:
            write_run(raw, m, r)
    times = pd.date_range("2026-05-01", "2026-05-07", freq="h")
    obs = pd.DataFrame({"time": times, "temp": 19.0, "temp_source": "metar"})
    obs.loc[obs["time"] == ZERO_HOUR, "temp"] = 0.0
    obs.loc[obs["time"] == EXCLUDED_HOUR, "temp"] = 3.0
    obs = obs[obs["time"] != MISSING_HOUR]
    obs_path = tmp_path / "obs.csv"
    obs.to_csv(obs_path, index=False)
    excl = tmp_path / "excl.csv"
    pd.DataFrame({"station_id": ["62366"], "valid_time_utc": [EXCLUDED_HOUR],
                  "observed_temp_c": [3.0], "reason": ["bad value"], "evidence": ["x"]}
                 ).to_csv(excl, index=False)
    rev = tmp_path / "rev.csv"
    pd.DataFrame({"station_id": ["62366"], "valid_time_utc": [REVIEWED_HOUR],
                  "meteostat_temp_c": [19.0], "archive_temp_c": [10.0], "decision": ["kept"],
                  "reason": ["r"], "evidence": ["e"]}).to_csv(rev, index=False)
    return dict(raw_dir=raw, observation_path=obs_path, exclusions_path=excl,
                reviewed_path=rev, runs=RUNS, tmp=tmp_path)


def build(inputs):
    args = {k: v for k, v in inputs.items() if k != "tmp"}
    return build_dataset(**args)


def row(df, model, hour):
    return df[(df["model_id"] == model) & (df["valid_time_utc"] == hour)
              & (df["run_init_time_utc"] == "2026-05-02")].iloc[0]


# --- parsing and normalization -------------------------------------------------------------
def test_cached_run_parsed_without_network(tmp_path):
    path = write_run(tmp_path, "gfs_global", RUNS[0])
    out = read_cached_run(path, "gfs_global", RUNS[0])
    assert len(out) == 96 and out["raw_file"].iloc[0] == path.name
    assert out["valid_time_utc"].iloc[0] == pd.Timestamp("2026-05-01 00:00")
    assert out["grid_elevation_m"].iloc[0] == 20.0


def test_output_is_utc_lead_1_to_72_with_provenance(inputs):
    df, summary = build(inputs)
    assert df["lead_hours"].min() == 1 and df["lead_hours"].max() == 72
    assert set(df["horizon"]) == {"001-024h", "025-048h", "049-072h"}
    assert df["valid_time_utc"].dt.tz is None and df["run_init_time_utc"].dt.tz is None
    assert (df["station_id"] == "62366").all()
    assert summary["rows_dropped_lead_0"] == len(MODELS) * len(RUNS)
    assert summary["rows_dropped_lead_over_72"] == len(MODELS) * len(RUNS) * 23
    r = row(df, "ecmwf_ifs", pd.Timestamp("2026-05-02 12:00"))
    assert r["observation_source"] == "metar" and r["observation_provider"] == "Meteostat"
    assert r["forecast_raw_file"].startswith("full_ecmwf_ifs_20260502")
    assert r["forecast_retrieved_at_utc"] == pd.Timestamp("2026-12-01 10:00", tz="UTC")
    assert pd.isna(r["observation_retrieved_at_utc"])  # not recorded for this file, not invented
    assert r["error_c"] == pytest.approx(21.0 - 19.0)


def test_missing_retrieval_time_is_not_invented(inputs):
    raw_path(inputs["raw_dir"], "gfs_global", RUNS[0]).with_suffix(".meta.json").unlink()
    df, _ = build(inputs)
    gfs0 = df[(df["model_id"] == "gfs_global") & (df["run_init_time_utc"] == RUNS[0])]
    assert gfs0["forecast_retrieved_at_utc"].isna().all()


# --- missing observations vs zero ----------------------------------------------------------
def test_missing_observation_is_not_zero_and_real_zero_is_kept(inputs):
    df, _ = build(inputs)
    miss = row(df, "gfs_global", MISSING_HOUR)
    assert np.isnan(miss["observed_temp_c"]) and np.isnan(miss["error_c"])
    assert pd.isna(miss["observation_source"]) and not miss["in_common_sample"]
    zero = row(df, "gfs_global", ZERO_HOUR)
    assert zero["observed_temp_c"] == 0.0 and zero["error_c"] == pytest.approx(20.5)
    assert zero["in_common_sample"]


# --- documented exclusion and reviewed hours -----------------------------------------------
def test_exclusion_flagged_and_removed_from_sample_but_value_kept(inputs):
    df, summary = build(inputs)
    r = row(df, "ecmwf_ifs", EXCLUDED_HOUR)
    assert r["observation_excluded"] and r["exclusion_reason"] == "bad value"
    assert r["observed_temp_c"] == 3.0 and not r["in_common_sample"]
    kept = row(df, "ecmwf_ifs", REVIEWED_HOUR)
    assert kept["observation_reviewed_kept"] and kept["in_common_sample"]
    assert not df.loc[df["observation_excluded"], "in_common_sample"].any()
    assert summary["rows_excluded_observation"] == 4  # lead 1-72 rows at that hour: 2 models x 2 runs


def test_stale_exclusion_value_is_rejected(inputs):
    pd.DataFrame({"station_id": ["62366"], "valid_time_utc": [EXCLUDED_HOUR],
                  "observed_temp_c": [99.0], "reason": ["r"], "evidence": ["e"]}
                 ).to_csv(inputs["exclusions_path"], index=False)
    with pytest.raises(DataValidationError, match="exclusions"):
        build(inputs)


def test_common_sample_needs_both_models(inputs):
    write_run(inputs["raw_dir"], "gfs_global", RUNS[1], hours=96)
    path = raw_path(inputs["raw_dir"], "gfs_global", RUNS[2])
    data = json.loads(path.read_text())
    data["hourly"]["temperature_2m"][30] = None
    path.write_text(json.dumps(data))
    df, _ = build(inputs)
    hour = pd.Timestamp("2026-05-04 06:00")  # lead 30 of the 3 May run
    both = df[(df["valid_time_utc"] == hour) & (df["run_init_time_utc"] == RUNS[2])]
    assert len(both) == 2 and not both["in_common_sample"].any()


# --- duplicates, missing inputs, lead-time consistency -------------------------------------
def test_missing_cached_file_names_the_input(inputs):
    victim = raw_path(inputs["raw_dir"], "ecmwf_ifs", RUNS[1])
    victim.unlink()
    with pytest.raises(FileNotFoundError, match=victim.name):
        build(inputs)


def test_duplicate_forecast_key_is_rejected(inputs):
    write_run(inputs["raw_dir"], "gfs_global", RUNS[0], duplicate=True)
    with pytest.raises(DataValidationError, match="duplicate forecast key"):
        build(inputs)


def test_duplicate_observation_time_is_rejected(inputs):
    obs = pd.read_csv(inputs["observation_path"])
    pd.concat([obs, obs.iloc[[5]]]).to_csv(inputs["observation_path"], index=False)
    with pytest.raises(DataValidationError, match="duplicate observation"):
        build(inputs)


def test_gap_inside_a_run_is_rejected(inputs):
    write_run(inputs["raw_dir"], "ecmwf_ifs", RUNS[0], drop_hour=10)
    with pytest.raises(DataValidationError, match="missing lead hours"):
        build(inputs)


def test_wrong_run_hour_and_negative_lead_detected():
    f = pd.DataFrame({"model_id": "ecmwf_ifs",
                      "run_init_time_utc": [pd.Timestamp("2026-05-01 06:00")] * 2,
                      "valid_time_utc": pd.to_datetime(["2026-05-01 05:00", "2026-05-01 06:00"]),
                      "forecast_temp_c": 20.0})
    problems = " | ".join(check_forecasts(f, ["ecmwf_ifs"], pd.DatetimeIndex(RUNS)))
    assert "not a 00 UTC" in problems and "before run time" in problems


def test_lead_time_consistency_check_catches_tampering(inputs):
    df, _ = build(inputs)
    assert check_matched(df) == []
    bad = df.copy()
    bad.loc[0, "lead_hours"] = bad.loc[0, "lead_hours"] + 1
    assert any("lead_hours" in p for p in check_matched(bad))


# --- repeatability --------------------------------------------------------------------------
def test_rerun_gives_identical_files_and_no_duplicates(inputs):
    out_dir = inputs["tmp"] / "processed"
    df1, s1 = build(inputs)
    files = write_outputs(df1, s1, out_dir)
    first = {p.name: p.read_bytes() for p in files if p.suffix != ".parquet"}
    df2, s2 = build(inputs)
    write_outputs(df2, s2, out_dir)
    assert {p.name: p.read_bytes() for p in files if p.suffix != ".parquet"} == first
    pd.testing.assert_frame_equal(df1, df2)
    csv = pd.read_csv(out_dir / f"{OUT_NAME}.csv")
    parquet = pd.read_parquet(out_dir / f"{OUT_NAME}.parquet")
    assert len(csv) == len(parquet) == len(df1)
    assert not csv.duplicated(["model_id", "run_init_time_utc", "valid_time_utc"]).any()
    assert not list(out_dir.glob("*.tmp"))
