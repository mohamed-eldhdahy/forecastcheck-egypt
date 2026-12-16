# Open-Meteo Source Audit (Session 1.1)

**Date:** 16 December 2026
**Endpoint:** `https://single-runs-api.open-meteo.com/v1/forecast`
**Requested point:** 30.1333, 31.4000 (Cairo International Airport)
**Evidence:** `notebooks/01_open_meteo_source_audit.ipynb`; raw probe responses in `data/raw/open_meteo/` (local, not committed)

## Verdict

**Go** for `ecmwf_ifs` and `gfs_global`, 2 m temperature.

## Tested results

| Check | ECMWF | GFS |
|---|---|---|
| Requested identifier | `ecmwf_ifs` | `gfs_global` |
| Name in error messages | `ecmwf_ifs` | `ncep_gfs013` |
| Returned grid point | 30.123022, 31.436916 | 30.165962, 31.40625 |
| Approx. distance from station | 3.7 km | 3.7 km |
| Returned elevation | 60 m | 60 m |
| Earliest run confirmed | 2024-03-14 00 UTC | 2026-04-02 00 UTC |
| Run before that | 2024-03-13: not available | 2026-04-01: not available |
| Cycles retrieved (2026-11-01) | 00, 06, 12, 18 | 00, 06, 12, 18 |
| Run of 2026-12-16 00 UTC | Available | Available |
| 72 hourly values, no nulls | Yes (all successful probes) | Yes (all successful probes) |
| Repeat request matches saved response | Yes | Yes |

- With `forecast_days=3`, each series started at the run time, including 06, 12 and 18 UTC runs.
- Units were `°C`; timestamps were ISO 8601 with timezone `GMT` (UTC+0).
- An unavailable run returns `error: true` with a `reason` (HTTP 400 in the probe that printed the status).

## From documentation, not tested

- ECMWF moved to IFS Cycle 50R1 from the 2026-05-12 06 UTC run.
- Runs of global models typically become available 4 to 6 hours after initialization.
- Free tier: non-commercial use only; under 10,000 calls/day, 5,000/hour, 600/minute; CC BY 4.0 attribution.

## Common comparison window

2026-04-02 onwards (limited by GFS). This does not cover a full year.

## Open items

- [ ] Missing runs inside the window: only sample dates were tested. Count gaps during backfill.
- [ ] Meaning of the returned elevation (likely the requested point, used for downscaling; unconfirmed).
- [ ] Only `temperature_2m` was tested.
- [ ] ECMWF cycle change: record the cycle per run; decide at Stage 4 whether the primary window starts 2026-05-13.
- [ ] Public deployment or promotion under the free tier: review terms before publishing.

## Proposed change to the blueprint (Section 6.1)

Keep all forecast hours 0 to 71 from each 00 UTC run and group them as Day 1, Day 2 and Day 3. Using only hours 24, 48 and 72 would test a single time of day (02:00 or 03:00 Cairo time).
