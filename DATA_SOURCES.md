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
