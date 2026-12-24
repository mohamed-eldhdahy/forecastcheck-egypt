"""PostgreSQL tests. They skip when the database is not reachable (start it with
`docker compose up -d`). Each test works in its own temporary schema, never in `public`."""
import json
import re
import uuid

import numpy as np
import pandas as pd
import psycopg
import pytest
from psycopg import sql

from forecastcheck.analytics.metrics import summarize
from forecastcheck.database.load import (
    COLUMNS, ROOT, LoadError, apply_schema, connect, load_snapshot)
from forecastcheck.pipeline.build import build_dataset, raw_path, write_outputs

MODELS = ["ecmwf_ifs", "gfs_global"]
RUNS = pd.date_range("2026-04-29", "2026-05-02", freq="D")
ZERO_HOUR = pd.Timestamp("2026-05-01 06:00")
EXCLUDED_HOUR = pd.Timestamp("2026-05-01 08:00")
ANALYTICS = (ROOT / "sql/analytics.sql").read_text(encoding="utf-8")


# --- fixtures -------------------------------------------------------------------------------
@pytest.fixture
def conn():
    try:
        c = connect()
    except psycopg.OperationalError as error:
        pytest.skip(f"PostgreSQL not reachable: {error}")
    name = f"fc_test_{uuid.uuid4().hex[:8]}"
    c.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(name)))
    c.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(name)))
    apply_schema(c)
    yield c
    c.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(name)))
    c.close()


@pytest.fixture
def dataset(tmp_path):
    """A small processed dataset built by the real pipeline from random cached inputs."""
    rng = np.random.default_rng(0)
    raw = tmp_path / "raw"
    raw.mkdir()
    for model in MODELS:
        for run in RUNS:
            times = pd.date_range(run, periods=96, freq="h")
            temps = (22 + rng.normal(0, 3, 96)).round(1).tolist()
            if model == "gfs_global" and run == RUNS[1]:
                temps = [None] * 96                      # an all-empty provider run
            elif model == "ecmwf_ifs" and run == RUNS[2]:
                temps[40] = None                         # a single missing forecast value
            data = {"latitude": 30.1, "longitude": 31.4, "elevation": 20.0,
                    "hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in times],
                               "temperature_2m": temps}}
            path = raw_path(raw, model, run)
            path.write_text(json.dumps(data))
            path.with_suffix(".meta.json").write_text(
                json.dumps({"retrieved_at_utc": "2026-12-01T10:00:00+00:00"}))
    times = pd.date_range("2026-04-29", "2026-05-06", freq="h")
    obs = pd.DataFrame({"time": times, "temp": rng.integers(15, 32, len(times)).astype(float),
                        "temp_source": "metar"})
    obs.loc[obs["time"] == ZERO_HOUR, "temp"] = 0.0
    obs.loc[obs["time"] == EXCLUDED_HOUR, "temp"] = 3.0
    obs = obs.drop(obs.sample(frac=0.05, random_state=1).index)
    obs = obs[obs["time"] != pd.Timestamp("2026-05-01 07:00")]
    obs_path = tmp_path / "obs.csv"
    obs.to_csv(obs_path, index=False)
    excl, rev = tmp_path / "excl.csv", tmp_path / "rev.csv"
    pd.DataFrame({"station_id": ["62366"], "valid_time_utc": [EXCLUDED_HOUR],
                  "observed_temp_c": [3.0], "reason": ["bad"], "evidence": ["e"]}
                 ).to_csv(excl, index=False)
    pd.DataFrame({"station_id": ["62366"], "valid_time_utc": [pd.Timestamp("2026-05-01 09:00")],
                  "meteostat_temp_c": [obs.set_index("time").loc["2026-05-01 09:00", "temp"]],
                  "archive_temp_c": [10.0], "decision": ["kept"], "reason": ["r"],
                  "evidence": ["e"]}).to_csv(rev, index=False)
    df, summary = build_dataset(raw, obs_path, excl, rev, RUNS)
    out_dir = tmp_path / "processed"
    csv_path, _, summary_path = write_outputs(df, summary, out_dir)
    return csv_path, summary_path


def read_csv(path):
    return pd.read_csv(path, parse_dates=["run_init_time_utc", "valid_time_utc"],
                       dtype={"exclusion_reason": "string", "observation_source": "string"})


def named_query(conn, name):
    block = re.search(rf"-- name: {name}\n(.*?)(?=\n-- name: |\Z)", ANALYTICS, re.S).group(1)
    cur = conn.execute(block)
    return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])


def count(conn, where="true"):
    return conn.execute(f"SELECT count(*) FROM forecast_verification WHERE {where}").fetchone()[0]


# --- schema and loading ---------------------------------------------------------------------
def test_session_is_utc_and_schema_is_repeatable(conn):
    assert conn.execute("SHOW timezone").fetchone()[0] == "UTC"
    apply_schema(conn)  # second run must not fail


def test_load_preserves_rows_nulls_flags_utc_and_precision(conn, dataset):
    csv_path, summary_path = dataset
    report = load_snapshot(conn, csv_path, summary_path)
    df = read_csv(csv_path)
    assert report["csv_rows"] == report["loaded_rows"] == len(df) == count(conn)
    assert report["rejected_rows"] == 0
    assert count(conn, "observed_temp_c IS NULL") == int(df["observed_temp_c"].isna().sum()) > 0
    assert count(conn, "forecast_temp_c IS NULL") == int(df["forecast_temp_c"].isna().sum()) > 0
    assert count(conn, "observed_temp_c = 0") == int((df["observed_temp_c"] == 0).sum()) > 0
    assert count(conn, "observation_excluded") == int(df["observation_excluded"].sum()) > 0
    assert count(conn, "observation_reviewed_kept") == int(df["observation_reviewed_kept"].sum()) > 0
    assert count(conn, "in_common_sample") == int(df["in_common_sample"].sum())
    assert count(conn, "exclusion_reason IS NOT NULL") == int(df["exclusion_reason"].notna().sum())
    row = conn.execute(
        "SELECT run_init_time_utc AT TIME ZONE 'UTC', valid_time_utc AT TIME ZONE 'UTC', "
        "forecast_retrieved_at_utc AT TIME ZONE 'UTC', observed_temp_c, error_c "
        "FROM forecast_verification WHERE model_id = 'ecmwf_ifs' "
        "AND run_init_time_utc = '2026-04-30 00:00+00' AND valid_time_utc = '2026-05-01 12:00+00'"
    ).fetchone()
    src = df[(df["model_id"] == "ecmwf_ifs") & (df["run_init_time_utc"] == "2026-04-30")
             & (df["valid_time_utc"] == "2026-05-01 12:00")].iloc[0]
    assert row[0] == pd.Timestamp("2026-04-30 00:00") and row[1] == pd.Timestamp("2026-05-01 12:00")
    assert row[2] == pd.Timestamp("2026-12-01 10:00")
    assert row[3] == src["observed_temp_c"] and row[4] == src["error_c"]  # exact doubles


def test_reload_does_not_duplicate(conn, dataset):
    csv_path, summary_path = dataset
    first = load_snapshot(conn, csv_path, summary_path)
    second = load_snapshot(conn, csv_path, summary_path)
    assert first == second and count(conn) == first["csv_rows"]
    dup = conn.execute("SELECT count(*) FROM (SELECT 1 FROM forecast_verification GROUP BY "
                       "model_id, run_init_time_utc, valid_time_utc HAVING count(*) > 1) d"
                       ).fetchone()[0]
    assert dup == 0


def test_bad_file_rolls_back_and_keeps_previous_data(conn, dataset, tmp_path):
    csv_path, summary_path = dataset
    load_snapshot(conn, csv_path, summary_path)
    before = conn.execute("SELECT count(*), sum(forecast_temp_c) FROM forecast_verification"
                          ).fetchone()
    lines = csv_path.read_text().splitlines()
    for name, content in {
        "duplicate": lines + [lines[1]],
        "bad_horizon": [lines[0]] + [lines[1].replace("001-024h", "999-999h")] + lines[2:],
        "bad_value": [lines[0]] + [lines[1].replace("2026-04-29", "not-a-date", 1)] + lines[2:],
    }.items():
        bad = tmp_path / f"{name}.csv"
        bad.write_text("\n".join(content) + "\n")
        with pytest.raises(LoadError):
            load_snapshot(conn, bad, None)
        assert conn.execute("SELECT count(*), sum(forecast_temp_c) FROM forecast_verification"
                            ).fetchone() == before, name


def test_wrong_header_is_rejected(conn, dataset, tmp_path):
    csv_path, _ = dataset
    lines = csv_path.read_text().splitlines()
    bad = tmp_path / "bad_header.csv"
    bad.write_text("\n".join([lines[0].replace("model_id", "model"), *lines[1:]]) + "\n")
    with pytest.raises(LoadError, match="columns differ"):
        load_snapshot(conn, bad, None)


def test_summary_mismatch_is_rejected(conn, dataset, tmp_path):
    csv_path, summary_path = dataset
    wrong = json.loads(summary_path.read_text())
    wrong["rows_output"] += 1
    wrong_path = tmp_path / "summary.json"
    wrong_path.write_text(json.dumps(wrong))
    with pytest.raises(LoadError, match="pipeline_summary"):
        load_snapshot(conn, csv_path, wrong_path)
    assert count(conn) == 0


def test_constraints_reject_inconsistent_rows(conn, dataset):
    load_snapshot(conn, *dataset)
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE forecast_verification SET horizon = '025-048h' "
                     "WHERE lead_hours = 1")
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE forecast_verification SET error_c = error_c + 1 "
                     "WHERE error_c IS NOT NULL")
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE forecast_verification SET in_common_sample = true "
                     "WHERE observation_excluded")


# --- SQL results agree with Python on the same data -----------------------------------------
def test_sql_metrics_match_python(conn, dataset):
    csv_path, summary_path = dataset
    load_snapshot(conn, csv_path, summary_path)
    sample = read_csv(csv_path).query("in_common_sample")
    keys = ["model_id", "horizon"]
    py = summarize(sample, keys)
    got = named_query(conn, "metrics_by_model_horizon")
    pd.testing.assert_frame_equal(got, py[list(got.columns)], check_exact=False, atol=1e-9,
                                  check_dtype=False)


def test_sql_month_hour_and_paired_difference_match_python(conn, dataset):
    csv_path, summary_path = dataset
    load_snapshot(conn, csv_path, summary_path)
    s = read_csv(csv_path).query("in_common_sample").copy()
    s["err"] = s["forecast_temp_c"] - s["observed_temp_c"]
    s["month"] = s["valid_time_utc"].dt.strftime("%Y-%m")
    s["cairo_hour"] = s["valid_time_utc"].dt.tz_localize("UTC").dt.tz_convert(
        "Africa/Cairo").dt.hour
    for name, key in [("monthly_mae_by_model", "month"), ("hour_of_day_by_model", "cairo_hour")]:
        py = (s.groupby([key, "model_id"]).agg(n=("err", "size"), mae=("err", lambda x: x.abs().mean()),
                                               bias=("err", "mean")).reset_index())
        got = named_query(conn, name)
        pd.testing.assert_frame_equal(got, py, check_exact=False, atol=1e-9, check_dtype=False)
    assert named_query(conn, "monthly_mae_by_model")["month"].nunique() == 2  # April and May
    mae = summarize(s, ["model_id", "horizon"]).pivot(index="horizon", columns="model_id",
                                                      values="mae")
    diff = named_query(conn, "paired_mae_difference").set_index("horizon")
    assert (diff["mae_diff_ecmwf_minus_gfs"] - (mae["ecmwf_ifs"] - mae["gfs_global"])).abs().max() < 1e-9
    assert diff["n_pairs"].tolist() == s[s["model_id"] == "gfs_global"].groupby("horizon").size().tolist()


# --- the real database against the frozen Stage 3 tables --------------------------------------
def read_stage3_table(path):
    table = pd.read_csv(path, header=[0, 1], index_col=0).dropna(how="all")
    table.index = table.index.astype(str)
    return table


def test_stage3_table_reader_handles_the_notebook_layout(tmp_path):
    frame = pd.DataFrame({"k": ["a", "a", "b", "b"], "model_id": ["x", "y", "x", "y"],
                          "mae": [1.0, 2.0, 3.0, 4.0], "bias": [0.1, 0.2, 0.3, 0.4]})
    table = frame.groupby(["k", "model_id"])[["mae", "bias"]].mean().unstack()
    table[("n_pairs", "per_model")] = [5, 6]
    path = tmp_path / "t.csv"
    table.to_csv(path)
    got = read_stage3_table(path)
    assert got.index.tolist() == ["a", "b"] and got[("mae", "y")].tolist() == [2.0, 4.0]


def test_real_database_reproduces_stage3_results():
    try:
        conn = connect()
    except psycopg.OperationalError as error:
        pytest.skip(f"PostgreSQL not reachable: {error}")
    with conn:
        if conn.execute("SELECT to_regclass('public.forecast_verification')").fetchone()[0] is None \
                or count(conn) == 0:
            pytest.skip("forecast_verification not loaded")
        reports = ROOT / "reports/initial_analysis"
        stage3 = pd.read_csv(reports / "model_metrics.csv")
        got = named_query(conn, "metrics_by_model_horizon")
        pd.testing.assert_frame_equal(got, stage3[list(got.columns)], check_exact=False,
                                      atol=1e-9, check_dtype=False)
        hour = read_stage3_table(reports / "error_by_cairo_hour.csv")
        month = read_stage3_table(reports / "error_by_month.csv")
        for name, key, ref in [("hour_of_day_by_model", "cairo_hour", hour),
                               ("monthly_mae_by_model", "month", month)]:
            sql_df = named_query(conn, name)
            sql_df[key] = sql_df[key].astype(str)
            wide = sql_df.pivot(index=key, columns="model_id", values=["mae", "bias"])
            for metric in ["mae", "bias"]:
                for model in ["ecmwf_ifs", "gfs_global"]:
                    diff = (wide[(metric, model)] - ref[(metric, model)].astype(float)).abs()
                    assert diff.max() < 1e-9, (name, metric, model)
            n_gfs = sql_df[sql_df["model_id"] == "gfs_global"].set_index(key)["n"]
            assert (n_gfs - ref[("n_pairs", "per_model")].astype(int)).abs().max() == 0
