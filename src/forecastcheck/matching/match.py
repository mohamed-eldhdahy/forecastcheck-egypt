"""Match forecast values to station observations at the exact same UTC hour."""
import pandas as pd

FORECAST_KEY = ["model_id", "run_init_time_utc", "valid_time_utc"]


def to_utc(times: pd.Series) -> pd.Series:
    """Return naive UTC timestamps. Naive input is taken to be UTC already."""
    return pd.to_datetime(times, utc=True).dt.tz_localize(None)


def _require_whole_hours(times: pd.Series, name: str) -> None:
    if times.isna().any() or (times != times.dt.floor("h")).any():
        raise ValueError(f"{name} has missing or off-the-hour timestamps")


def match(forecasts: pd.DataFrame, observations: pd.DataFrame) -> pd.DataFrame:
    """Left-join observations onto forecasts. Unmatched forecasts are kept.

    forecasts: model_id, run_init_time_utc, valid_time_utc, forecast_temp_c
    observations: valid_time_utc, observed_temp_c, observation_source
    Any other columns (for example provenance) are carried through.

    Adds lead_hours (authoritative), lead_window (24-hour bucket of lead hours,
    e.g. "00-23h") and is_initialization_hour (lead 0: the model's value at
    initialization time, not a forecast made ahead of time).
    """
    f, o = forecasts.copy(), observations.copy()
    for frame, column, name in [
        (f, "run_init_time_utc", "run time"),
        (f, "valid_time_utc", "forecast valid time"),
        (o, "valid_time_utc", "observation time"),
    ]:
        frame[column] = to_utc(frame[column])
        _require_whole_hours(frame[column], name)

    if f.duplicated(FORECAST_KEY).any():
        raise ValueError("duplicate forecast keys")
    if o.duplicated("valid_time_utc").any():
        raise ValueError("duplicate observation times")

    lead = (f["valid_time_utc"] - f["run_init_time_utc"]) / pd.Timedelta("1h")
    if (lead < 0).any():
        raise ValueError("valid time is before run time")
    f["lead_hours"] = lead.astype(int)
    start = f["lead_hours"] // 24 * 24
    f["lead_window"] = [f"{s:02d}-{s + 23:02d}h" for s in start]
    f["is_initialization_hour"] = f["lead_hours"] == 0

    matched = f.merge(o, on="valid_time_utc", how="left", validate="many_to_one")
    if "observation_model_filled" in matched:  # stays empty on unmatched rows
        matched["observation_model_filled"] = matched["observation_model_filled"].astype("boolean")
    matched["error_c"] = matched["forecast_temp_c"] - matched["observed_temp_c"]
    return matched
