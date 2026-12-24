"""Load Open-Meteo single runs (cached on disk) and the saved Cairo observations."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL = "https://single-runs-api.open-meteo.com/v1/forecast"


def fetch_run(model: str, run: pd.Timestamp, raw_dir: Path, lat: float, lon: float,
              forecast_days: int = 4) -> pd.DataFrame:
    """Return one model run. A saved response is reused; errors are raised, not saved."""
    path = raw_dir / f"full_{model}_{run:%Y%m%dT%H%M}.json"
    if not path.exists():
        params = {"latitude": lat, "longitude": lon, "hourly": "temperature_2m",
                  "models": model, "run": f"{run:%Y-%m-%dT%H:%M}",
                  "forecast_days": forecast_days, "timezone": "UTC"}
        r = requests.get(URL, params=params, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
        meta = {"url": r.url, "retrieved_at_utc": datetime.now(timezone.utc).isoformat()}
        path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2))
        path.write_bytes(r.content)
        time.sleep(0.2)  # stay well inside the free-tier limits
    return read_cached_run(path, model, run)


def read_cached_run(path: Path, model: str, run: pd.Timestamp) -> pd.DataFrame:
    """Parse one saved Open-Meteo response. Never downloads."""
    data = json.loads(Path(path).read_bytes())
    return pd.DataFrame({
        "model_id": model, "run_init_time_utc": run,
        "valid_time_utc": pd.to_datetime(data["hourly"]["time"]),
        "forecast_temp_c": data["hourly"]["temperature_2m"],
        "grid_lat": data["latitude"], "grid_lon": data["longitude"],
        "grid_elevation_m": data["elevation"], "raw_file": Path(path).name,
    })


def load_observations(path: Path) -> pd.DataFrame:
    """Read the saved Meteostat CSV (model=False) and attach provenance."""
    obs = pd.read_csv(path, parse_dates=["time"]).rename(columns={
        "time": "valid_time_utc", "temp": "observed_temp_c",
        "temp_source": "observation_source"})
    obs = obs.dropna(subset=["observed_temp_c"])
    meta_path = path.with_suffix(".meta.json")
    retrieved = (json.loads(meta_path.read_text())["retrieved_at_utc"]
                 if meta_path.exists() else None)
    obs["observation_provider"] = "Meteostat"
    obs["observation_model_filled"] = False
    obs["observation_raw_file"] = path.name
    obs["observation_retrieved_at_utc"] = pd.to_datetime(retrieved, utc=True)
    return obs
