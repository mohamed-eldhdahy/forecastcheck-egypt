# Data Sources

| | Forecasts | Observations |
|---|---|---|
| Provider | [Open-Meteo](https://open-meteo.com/) | [Meteostat](https://meteostat.net/) |
| Access | Single Runs API | Python library 2.3.2, `model=False` |
| Data | `ecmwf_ifs`, `gfs_global` 2 m temperature | Station 62366 hourly temperature (METAR) |
| Update cadence (per documentation) | Model runs every 6 hours | Recent data may lag up to 24 hours |
| License | CC BY 4.0; free API is non-commercial only | CC BY 4.0 |
| Limitations | Grid cell, not a point; model versions change | Whole degrees; gaps; one airport station |

Timestamp verification used the Iowa State University (IEM) METAR archive.
Educational and analytical use. Not for safety-critical decisions.

Known data issue: Meteostat shows 3 C for station 62366 at 2026-09-03 18:00 UTC, while the raw METAR
report (checked in the Iowa State archive) says 33 C. That hour is excluded from verification through
`configs/observation_exclusions.csv`; see `reports/initial_analysis/outlier_investigation.md`.

The independent archive also contains isolated odd reports (for example 2026-04-23 08:00 and
2026-08-29 12:00 UTC). These were reviewed against neighbouring reports and the forecasts, and
Meteostat's values were kept (`configs/observation_reviewed_kept.csv`).
