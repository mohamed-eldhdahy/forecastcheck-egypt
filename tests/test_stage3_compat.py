"""Reproduces the frozen Stage 3 model_metrics.csv from the pipeline output (skipped if the
processed dataset has not been built on this machine)."""
import pandas as pd
import pytest

from forecastcheck.analytics.metrics import summarize
from forecastcheck.pipeline.build import OUT_NAME, ROOT

DATASET = ROOT / "data/processed" / f"{OUT_NAME}.csv"
STAGE3 = ROOT / "reports/initial_analysis/model_metrics.csv"


@pytest.mark.skipif(not (DATASET.exists() and STAGE3.exists()), reason="dataset not built")
def test_pipeline_reproduces_stage3_metrics():
    df = pd.read_csv(
        DATASET, parse_dates=["run_init_time_utc", "valid_time_utc"],
        usecols=["model_id", "run_init_time_utc", "valid_time_utc", "horizon",
                 "forecast_temp_c", "observed_temp_c", "in_common_sample"],
        dtype={"in_common_sample": "bool",
               "forecast_temp_c": "float64", "observed_temp_c": "float64"})
    new = summarize(df[df["in_common_sample"]], ["model_id", "horizon"])
    old = pd.read_csv(STAGE3)
    pd.testing.assert_frame_equal(new.reset_index(drop=True), old, check_exact=False, atol=1e-9)
