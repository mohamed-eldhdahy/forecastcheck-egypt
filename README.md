# ForecastCheck Egypt

API-driven weather forecast verification and analytics for Egypt.

Compare archived global weather model runs (Open-Meteo) against station observations (Meteostat) to measure forecast accuracy by model, lead time, and location.

## Status

| Stage | State |
|---|---|
| 0. Workspace and scaffold | Completed |
| 1. Data-source audit | Initial audit completed |
| 2. Forecast-observation matching | Pilot completed |
| 3. Initial forecast analysis | Next |

**Pilot (Cairo airport, ECMWF IFS and GFS, 00 UTC runs of 1-7 November 2026):** 718 of 1,008
forecast records matched a station observation (71.2%). This shows matching works; it is not
an accuracy result. See the [matching quality report](reports/matching/matching_quality_report.md).

## Data sources & attribution

- Forecasts: [Open-Meteo](https://open-meteo.com/) — CC BY 4.0
- Observations: [Meteostat](https://meteostat.net/) — CC BY 4.0

This project is for educational and analytical purposes. Not for safety-critical decisions. Follow official weather alerts.

## Documentation

- [PROJECT_BLUEPRINT.md](PROJECT_BLUEPRINT.md) — scope, stages, and plan
- [DATA_SOURCES.md](DATA_SOURCES.md) — source details and licensing