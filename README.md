# ForecastCheck Egypt

API-driven weather forecast verification and analytics for Egypt.

Compare archived global weather model runs (Open-Meteo) against station observations (Meteostat) to measure forecast accuracy by model, lead time, and location.

## Status

| Stage | State |
|---|---|
| 0. Workspace and scaffold | Completed |
| 1. Data-source audit | Completed |
| 2. Forecast-observation matching | Completed |
| 3. Initial forecast analysis | Completed |
| 4. Final specification | Next |

## Initial results

Cairo International Airport (station 62366), ECMWF IFS and GFS Global as delivered by Open-Meteo,
00 UTC runs, 2 April to 15 December 2026.

GFS had the lower average temperature error than ECMWF IFS at all three horizons (1-24, 25-48 and
49-72 hours ahead), and the 95% intervals of the difference exclude zero. Both models show a daily
bias cycle (too warm in the afternoon, too cold overnight), and the gap between them depends on the
hour and the month. One observation hour containing a transcription error was excluded after
checking it against the raw METAR report. These results are for one airport station, one run time and
one period; they do not show that either model is better in general. Figures are in the report below.

- [Initial results report](reports/initial_analysis/initial_results.md)
- [Outlier investigation](reports/initial_analysis/outlier_investigation.md)
- [Matching quality report](reports/matching/matching_quality_report.md) (Stage 2 pilot: 718 of 1,008 forecast records matched)

## Data sources & attribution

- Forecasts: [Open-Meteo](https://open-meteo.com/) — CC BY 4.0
- Observations: [Meteostat](https://meteostat.net/) — CC BY 4.0

This project is for educational and analytical purposes. Not for safety-critical decisions. Follow official weather alerts.

## Documentation

- [PROJECT_BLUEPRINT.md](PROJECT_BLUEPRINT.md) — scope, stages, and plan
- [DATA_SOURCES.md](DATA_SOURCES.md) — source details and licensing