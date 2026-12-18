# Architecture

Status: **draft for review** (Stage 4, revision 2: multi-city). Design only; nothing built.

## Diagram

```text
configs/cities.yaml  (location registry: location_id, station, coordinates, status)
          |
          | drives every step below; one code path for all locations
          v
 +---------------------------+       +---------------------------+
 | Forecast source client    |       | Observation source client |
 | Open-Meteo Single Runs    |       | Meteostat (model=False)   |
 | per location, model, run  |       | per station               |
 +-------------+-------------+       +-------------+-------------+
               |                                   |
               +------------------+----------------+
                                  v
                    RAW  (immutable, per location)
        JSON / CSV as received + request metadata + retrieval time
                                  |
                                  v
                    STAGING  (validation and normalization)
        UTC, units, types, range, duplicates, source labels, model_filled=false
                                  |
          +-----------------------+------------------------+
          |                                                |
          v                                                v
 STATION VALIDATION GATE (G1-G8)                  PostgreSQL storage
 reports/station_validation/<location>.md   dim_location, dim_station, location_station,
 status: candidate -> validated | rejected  dim_weather_model, forecast_run, fact_forecast_hourly,
          |                                 fact_observation_hourly, observation_review,
          |   only benchmark + validated    station_validation_result, etl_run_log
          +-------- locations proceed ------>   |
                                                v
                                   Matching (exact UTC hour)
                                                |
                                                v
                              fact_forecast_verification
                                                |
                                                v
                          SQL analytical views (per location)
                                                |
                                                v
                                    Power BI Desktop report
                       (location selector, city comparison page)
```

Independent IEM METAR archive access is used by the validation gate as a check only. It never
writes observation values into storage.

## Components and responsibilities

| Component | Responsibility | Must not |
|---|---|---|
| Location registry (`configs/cities.yaml`) | The only place a location, its station, coordinates and status are defined | Contain logic, or list a city as validated without a passing report |
| Forecast client | Build the request, call the API with timeout and bounded retries, save the raw response and metadata, parse | Save an error response as data; hard-code a city |
| Observation client | Retrieve hourly station data with `model=False`, save the raw response with retrieval time | Accept model-filled values; fill gaps from another source |
| Raw store | Keep source responses exactly as received, per location | Be edited or overwritten |
| Staging / validation | Normalize and enforce the checks in the specification | Delete records silently; remove outliers without recorded evidence |
| Station validation gate | Run G1 to G8, write one report per location, record results | Pass a location on judgement alone; use thresholds that differ per city |
| PostgreSQL | Store typed, keyed data with unique constraints and upserts | Hold untraceable rows (each row links to its raw file) |
| Matching | Join forecast and observation on the exact UTC hour, compute lead and error | Round, interpolate or fill |
| Analytical views | Compute metrics per location x model x horizon (and hour, month) | Pool locations without the documented method |
| Power BI | Present the views | Hide metric logic in DAX; show an unlabelled overall metric |

## Location-aware keys

| Object | Key |
|---|---|
| Forecast run | model + location + run initialization time |
| Forecast value | run + valid time (temperature only) |
| Observation | station + valid time + source label |
| Verification row | one forecast value + one eligible observation |
| Location to station | location + station + effective period (one active station per location) |

The grid actually used by the provider (returned latitude, longitude, elevation) is stored per
run, because it can differ between models and locations.

## Layers

- **Raw:** one file per request under per-location folders, with `.meta.json`.
- **Staging:** consistent names, UTC timestamps, validated types, provenance columns.
- **Analytical:** `fact_forecast_verification` and metric views. The common sample (both models
  and an observation present) is computed in a view, not stored.

## Persistence and refresh

- Local PostgreSQL in Docker for development. No hosted provider selected.
- GitHub Actions runs tests only. It does not host a database.
- Refresh is a manual command that fetches missing runs for validated locations and is safe to
  repeat.

## Reproducibility constraints

- The Cairo-only configuration must reproduce the Stage 3 benchmark.
- Adding a location changes the registry and, after validation, the data, but not the code.
- Open-Meteo Single Runs archive availability may change; raw files already saved are the
  record of what was retrieved.
