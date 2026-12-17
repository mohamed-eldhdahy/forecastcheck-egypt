import numpy as np
import pandas as pd
import pytest

from forecastcheck.analytics.metrics import add_horizon, common_sample, mae_difference, summarize


def frame(model, forecasts, observed, lead=1):
    n = len(forecasts)
    run = pd.date_range("2026-05-01", periods=n, freq="D")
    return pd.DataFrame({
        "model_id": model, "run_init_time_utc": run,
        "valid_time_utc": run + pd.Timedelta(hours=lead), "lead_hours": lead,
        "forecast_temp_c": forecasts, "observed_temp_c": observed,
    })


def test_metrics_by_hand():
    out = summarize(frame("a", [21.0, 17.0], [20.0, 20.0]), ["model_id"]).iloc[0]
    assert out["n"] == 2
    assert out["mae"] == 2.0
    assert out["bias"] == -1.0
    assert out["rmse"] == pytest.approx(np.sqrt(5))


def test_horizon_edges():
    df = pd.DataFrame({"lead_hours": [0, 1, 24, 25, 48, 49, 72, 73]})
    assert add_horizon(df)["horizon"].tolist() == [
        "001-024h", "001-024h", "025-048h", "025-048h", "049-072h", "049-072h"]


def test_common_sample_needs_every_model():
    a = frame("a", [21.0, 21.0], [20.0, 20.0])
    b = frame("b", [22.0, np.nan], [20.0, 20.0])
    out = common_sample(pd.concat([a, b]))
    assert len(out) == 2
    assert out["run_init_time_utc"].nunique() == 1


def test_constant_difference_has_a_tight_interval():
    obs = [20.0] * 30
    df = pd.concat([frame("a", [21.0] * 30, obs), frame("b", [23.0] * 30, obs)])
    out = mae_difference(df, "a", "b", n_boot=200)
    assert out["difference"] == -2.0
    assert out["ci_low"] == out["ci_high"] == -2.0
    assert out["n"] == 30
