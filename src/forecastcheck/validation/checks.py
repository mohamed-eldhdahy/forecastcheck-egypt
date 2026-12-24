"""Input and output checks for the matched dataset. Each check returns a list of problems."""
import pandas as pd

from forecastcheck.analytics.metrics import HORIZONS

TEMP_RANGE_C = (-30.0, 60.0)  # physically absurd values only; Stage 3 review rules unchanged


class DataValidationError(ValueError):
    """Raised with every problem found, not just the first."""


def raise_if_any(problems: list[str]) -> None:
    if problems:
        shown = "\n - ".join(problems[:20])
        more = f"\n ... and {len(problems) - 20} more" if len(problems) > 20 else ""
        raise DataValidationError(f"{len(problems)} validation problem(s):\n - {shown}{more}")


def _whole_hours(times: pd.Series) -> bool:
    return not times.isna().any() and bool((times == times.dt.floor("h")).all())


def check_forecasts(f: pd.DataFrame, models: list[str], runs: pd.DatetimeIndex) -> list[str]:
    """Raw forecast rows after UTC normalization, before matching."""
    problems = []
    for column in ["run_init_time_utc", "valid_time_utc"]:
        if not _whole_hours(f[column]):
            problems.append(f"{column}: missing or off-the-hour timestamps")
    key = ["model_id", "run_init_time_utc", "valid_time_utc"]
    n_dup = int(f.duplicated(key).sum())
    if n_dup:
        problems.append(f"{n_dup} duplicate forecast key(s) {key}")
    if set(f["model_id"]) != set(models):
        problems.append(f"models found {sorted(set(f['model_id']))}, expected {sorted(models)}")
    expected = set(pd.DatetimeIndex(runs))
    if not set(f["run_init_time_utc"]) <= expected:
        problems.append("run times outside the expected daily 00 UTC list")
    if (f["run_init_time_utc"].dt.hour != 0).any():
        problems.append("a run is not a 00 UTC initialization")
    lead = (f["valid_time_utc"] - f["run_init_time_utc"]) / pd.Timedelta("1h")
    if (lead < 0).any():
        problems.append(f"{int((lead < 0).sum())} row(s) with valid time before run time")
    spans = f.assign(lead=lead).groupby(["model_id", "run_init_time_utc"])["lead"].agg(
        ["min", "max", "nunique"])
    gaps = spans[(spans["max"] - spans["min"] + 1) != spans["nunique"]]
    if len(gaps):
        problems.append(f"{len(gaps)} run(s) with missing lead hours inside the run")
    low, high = TEMP_RANGE_C
    values = f["forecast_temp_c"].dropna()
    if ((values < low) | (values > high)).any():
        problems.append(f"forecast values outside {low} to {high} C")
    return problems


def check_observations(o: pd.DataFrame) -> list[str]:
    problems = []
    if not _whole_hours(o["valid_time_utc"]):
        problems.append("observation times missing or off the hour")
    n_dup = int(o.duplicated("valid_time_utc").sum())
    if n_dup:
        problems.append(f"{n_dup} duplicate observation time(s)")
    if o["observed_temp_c"].isna().any():
        problems.append("observation rows with a missing temperature should have been dropped")
    low, high = TEMP_RANGE_C
    if ((o["observed_temp_c"] < low) | (o["observed_temp_c"] > high)).any():
        problems.append(f"observed values outside {low} to {high} C")
    if o["observation_model_filled"].astype(bool).any():
        problems.append("model-filled observations present")
    return problems


def check_decision_files(o: pd.DataFrame, exclusions: pd.DataFrame, reviewed: pd.DataFrame,
                         station_id: str) -> list[str]:
    """Exclusion and reviewed rows must still point at the observation they were written for."""
    problems = []
    by_time = o.set_index("valid_time_utc")["observed_temp_c"]
    for name, table, column in [("exclusions", exclusions, "observed_temp_c"),
                                ("reviewed", reviewed, "meteostat_temp_c")]:
        if not (table["station_id"].astype(str) == station_id).all():
            problems.append(f"{name}: rows for a station other than {station_id}")
        for row in table.itertuples():
            t = row.valid_time_utc
            if t not in by_time.index:
                problems.append(f"{name}: no observation at {t}")
            elif by_time[t] != getattr(row, column):
                problems.append(f"{name}: {t} is {by_time[t]} in the data, "
                                f"{getattr(row, column)} in the file")
    return problems


def check_matched(df: pd.DataFrame) -> list[str]:
    """Output dataset: lead times, horizons and keys are consistent."""
    problems = []
    key = ["model_id", "run_init_time_utc", "valid_time_utc"]
    if df.duplicated(key).any():
        problems.append(f"{int(df.duplicated(key).sum())} duplicate output key(s)")
    lead = (df["valid_time_utc"] - df["run_init_time_utc"]) / pd.Timedelta("1h")
    if not (lead == df["lead_hours"]).all():
        problems.append("lead_hours does not equal valid time minus run time")
    if not df["lead_hours"].between(1, 72).all():
        problems.append("lead hours outside 1 to 72 in the evaluation dataset")
    for label, (first, last) in HORIZONS.items():
        bad = df[(df["horizon"] == label) & ~df["lead_hours"].between(first, last)]
        if len(bad):
            problems.append(f"{len(bad)} row(s) with lead outside horizon {label}")
    if (df["horizon"] == "").any():
        problems.append("rows without a horizon label")
    both = df["forecast_temp_c"].notna() & df["observed_temp_c"].notna()
    if df.loc[~both, "error_c"].notna().any():
        problems.append("error_c present where forecast or observation is missing")
    if df.loc[df["observed_temp_c"].isna(), "observation_source"].notna().any():
        problems.append("observation provenance present on rows with no observation")
    return problems
