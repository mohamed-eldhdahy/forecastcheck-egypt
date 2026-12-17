# Matching Quality Report: pilot sample

## A. Configuration

- Location: Cairo International Airport, station 62366
- Models: ECMWF IFS (`ecmwf_ifs`) and GFS Global (`gfs_global`)
- Initialization cycle: 00 UTC
- Run period: 2026-11-01 to 2026-11-07
- Forecast length: 72 hourly values per run (lead hours 0 to 71; lead 72 is not included)
- Variable: temperature_2m
- Observations: Meteostat, `model=False`
- Observation file: `cairo_62366_obs_20260402_20261215.csv`; retrieval time: not recorded for this file (downloaded before retrieval times were logged)

## B. Matching results

- Forecast records: 1008
- Matched: 718
- Unmatched: 290
- Coverage: 71.2%
- Duplicate forecast keys: 0
- Observation source field: metar

| Model | Lead window | Matched | Total | Coverage |
|---|---|---|---|---|
| ecmwf_ifs | 00-23h | 125 | 168 | 74.4% |
| ecmwf_ifs | 24-47h | 118 | 168 | 70.2% |
| ecmwf_ifs | 48-71h | 116 | 168 | 69.0% |
| gfs_global | 00-23h | 125 | 168 | 74.4% |
| gfs_global | 24-47h | 118 | 168 | 70.2% |
| gfs_global | 48-71h | 116 | 168 | 69.0% |

Lead hour 0 is the value at initialization time, not a forecast made ahead of time.
It is flagged by `is_initialization_hour` and sits inside the 00-23h window.

## C. Missing observations

- Unique missing observation hours: 52 of 216 examined
  (2026-11-01 to 2026-11-09).
- Found in the independent IEM archive: 15.
- Not found in that IEM check: 37.

52 missing timestamps produce 290 unmatched forecast records because both
models and several overlapping runs need the same hour.

Missing values are not filled from IEM. They stay out of the matched dataset until
compatibility and provenance are established. Hours are listed in
`unmatched_observation_hours.csv`.

## D. Limitations

- Single-station pilot.
- Station observations are missing for some hours.
- The model grid point is close to the station but not identical.
- Seven daily runs only, not the full archive.
- These results show that matching is feasible. They say nothing yet about forecast accuracy.
