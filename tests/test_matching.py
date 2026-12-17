import pandas as pd
import pytest

from forecastcheck.matching.match import match, to_utc


def forecasts(valid):
    return pd.DataFrame({
        "model_id": "m",
        "run_init_time_utc": pd.Timestamp("2026-11-01 00:00"),
        "valid_time_utc": pd.to_datetime(valid),
        "forecast_temp_c": 20.0,
    })


def observations(times, temps):
    return pd.DataFrame({
        "valid_time_utc": pd.to_datetime(times),
        "observed_temp_c": temps,
        "observation_source": "metar",
    })


def test_local_time_is_converted_to_utc():
    local = pd.Series(pd.to_datetime(["2026-11-01 02:00"]).tz_localize("Africa/Cairo"))
    assert to_utc(local)[0] == pd.Timestamp("2026-11-01 00:00")


def test_lead_hours_and_lead_window():
    f = forecasts(["2026-11-01 00:00", "2026-11-01 23:00", "2026-11-02 00:00", "2026-11-03 23:00"])
    out = match(f, observations(["2026-11-01 00:00"], [19.0]))
    assert out["lead_hours"].tolist() == [0, 23, 24, 71]
    assert out["lead_window"].tolist() == ["00-23h", "00-23h", "24-47h", "48-71h"]


def test_only_lead_zero_is_the_initialization_hour():
    f = forecasts(["2026-11-01 00:00", "2026-11-01 01:00", "2026-11-02 00:00"])
    out = match(f, observations(["2026-11-01 00:00"], [19.0]))
    assert out["is_initialization_hour"].tolist() == [True, False, False]


def test_lead_72_is_not_placed_in_the_48_to_71_window():
    out = match(forecasts(["2026-11-04 00:00"]), observations(["2026-11-04 00:00"], [19.0]))
    assert out["lead_window"].tolist() == ["72-95h"]


def test_observation_provenance_is_carried_through():
    o = observations(["2026-11-01 00:00"], [19.0])
    o["observation_raw_file"] = "obs.csv"
    o["observation_model_filled"] = False
    out = match(forecasts(["2026-11-01 00:00", "2026-11-01 01:00"]), o)
    assert out["observation_raw_file"].iloc[0] == "obs.csv"
    assert out["observation_model_filled"].iloc[0] == False  # noqa: E712
    assert pd.isna(out["observation_model_filled"].iloc[1])


def test_exact_match_and_missing_hour_is_kept():
    f = forecasts(["2026-11-01 00:00", "2026-11-01 01:00"])
    out = match(f, observations(["2026-11-01 00:00"], [19.0]))
    assert out["error_c"].iloc[0] == 1.0
    assert pd.isna(out["observed_temp_c"].iloc[1])
    assert len(out) == 2


def test_duplicate_forecast_is_rejected():
    f = forecasts(["2026-11-01 00:00", "2026-11-01 00:00"])
    with pytest.raises(ValueError, match="duplicate forecast"):
        match(f, observations(["2026-11-01 00:00"], [19.0]))


def test_duplicate_observation_is_rejected():
    o = observations(["2026-11-01 00:00", "2026-11-01 00:00"], [19.0, 20.0])
    with pytest.raises(ValueError, match="duplicate observation"):
        match(forecasts(["2026-11-01 00:00"]), o)


def test_off_hour_observation_is_rejected():
    with pytest.raises(ValueError, match="off-the-hour"):
        match(forecasts(["2026-11-01 00:00"]), observations(["2026-11-01 00:30"], [19.0]))


def test_valid_time_before_run_is_rejected():
    with pytest.raises(ValueError, match="before run time"):
        match(forecasts(["2026-10-31 23:00"]), observations(["2026-11-01 00:00"], [19.0]))
