"""Forecast error metrics. error = forecast - observation."""
import numpy as np
import pandas as pd

HORIZONS = {"001-024h": (1, 24), "025-048h": (25, 48), "049-072h": (49, 72)}
SAMPLE_KEY = ["run_init_time_utc", "valid_time_utc"]


def add_horizon(df: pd.DataFrame) -> pd.DataFrame:
    """Label lead hours 1-72. Hour 0 and anything beyond 72 are dropped."""
    out = df[df["lead_hours"].between(1, 72)].copy()
    out["horizon"] = ""
    for label, (first, last) in HORIZONS.items():
        out.loc[out["lead_hours"].between(first, last), "horizon"] = label
    return out


def common_sample(df: pd.DataFrame) -> pd.DataFrame:
    """Keep run/valid-time pairs for which every model has a forecast and an observation."""
    ok = df.dropna(subset=["forecast_temp_c", "observed_temp_c"])
    n_models = df["model_id"].nunique()
    counts = ok.groupby(SAMPLE_KEY)["model_id"].transform("nunique")
    return ok[counts == n_models].copy()


def summarize(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    rows = []
    for keys, group in df.groupby(by):
        error = group["forecast_temp_c"] - group["observed_temp_c"]
        rows.append({
            **dict(zip(by, keys)),
            "n": len(error),
            "n_runs": group["run_init_time_utc"].nunique(),
            "mae": error.abs().mean(),
            "rmse": np.sqrt((error ** 2).mean()),
            "bias": error.mean(),
            "median_ae": error.abs().median(),
            "p90_ae": error.abs().quantile(0.9),
        })
    return pd.DataFrame(rows)


def mae_difference(df: pd.DataFrame, model_a: str, model_b: str, block_days: int = 7,
                   n_boot: int = 5000, seed: int = 0) -> dict:
    """MAE(a) - MAE(b) on paired rows, with a 95% moving-block bootstrap interval.

    Whole blocks of consecutive run dates are resampled, because errors on nearby
    hours and days are not independent. Negative means model_a has the lower error.
    """
    abs_error = (df["forecast_temp_c"] - df["observed_temp_c"]).abs()
    wide = df.assign(ae=abs_error).pivot(index=SAMPLE_KEY, columns="model_id", values="ae")
    diff = (wide[model_a] - wide[model_b]).dropna()
    daily = diff.groupby(level="run_init_time_utc").agg(["sum", "count"]).sort_index()
    total, count = daily["sum"].to_numpy(), daily["count"].to_numpy()
    days = len(daily)
    if days < block_days:
        raise ValueError("fewer run dates than one block")

    rng = np.random.default_rng(seed)
    blocks = -(-days // block_days)
    starts = rng.integers(0, days - block_days + 1, size=(n_boot, blocks))
    index = (starts[:, :, None] + np.arange(block_days)).reshape(n_boot, -1)[:, :days]
    boot = total[index].sum(axis=1) / count[index].sum(axis=1)
    low, high = np.percentile(boot, [2.5, 97.5])
    return {"difference": total.sum() / count.sum(), "ci_low": low, "ci_high": high,
            "n": int(count.sum()), "n_runs": days}
