# Data Dictionary

Status: **draft for review** (Stage 4, revision 2: multi-city). Tables are a design, not yet
created. Existing Stage 3 column names are kept where they exist, so Cairo files remain valid.

Conventions: all times are UTC (`timestamptz`) unless stated; temperatures are degrees Celsius;
`error_c = forecast - observation`; lead hours are whole hours.

## Configuration: `configs/cities.yaml`

| Field | Type | Description |
|---|---|---|
| `location_id` | text | Short unique id, for example `cairo`. Primary key |
| `display_name` | text | Name shown to users |
| `station_id` | text | Meteostat station id |
| `icao` | text | Station ICAO code, used for the independent archive check |
| `latitude`, `longitude` | float | Requested forecast coordinates; for new cities, taken from station metadata (gate G1) |
| `timezone` | text | `Africa/Cairo` (local-hour analysis only) |
| `status` | text | `benchmark`, `candidate`, `validated`, `rejected` |
| `validation_report` | text | Relative path to the validation report |

Cairo coordinates already used in Stage 3: 30.1333, 31.4.

## Dimension tables

### `dim_location`
| Column | Type | Description |
|---|---|---|
| `location_id` | text PK | As in the registry |
| `display_name` | text | |
| `requested_lat`, `requested_lon` | double | Coordinates sent to the forecast API |
| `status` | text | Registry status at load time |

### `dim_station`
| Column | Type | Description |
|---|---|---|
| `station_id` | text PK | Meteostat id, for example 62366 |
| `icao` | text | For example HECA |
| `name` | text | |
| `latitude`, `longitude` | double | From station metadata |
| `elevation_m` | double | From station metadata |
| `metadata_retrieved_at_utc` | timestamptz | When the metadata was read |

### `location_station`
| Column | Type | Description |
|---|---|---|
| `location_id` | text FK | |
| `station_id` | text FK | |
| `valid_from`, `valid_to` | date | Period the station represents the location; one active row per location |

### `dim_weather_model`
| Column | Type | Description |
|---|---|---|
| `model_id` | text PK | `ecmwf_ifs`, `gfs_global` (the id sent to the API) |
| `provider` | text | Open-Meteo |
| `resolved_model` | text | Model the API reports using (for GFS, `ncep_gfs013`) |
| `notes` | text | Version changes, for example ECMWF IFS Cycle 50R1 from the 2026-05-12 06 UTC run |

## Forecast tables

### `forecast_run`
One row per model, location and initialization.

| Column | Type | Description |
|---|---|---|
| `run_id` | bigint PK | |
| `model_id` | text FK | |
| `location_id` | text FK | |
| `run_init_time_utc` | timestamptz | 00 UTC for the MVP |
| `grid_lat`, `grid_lon` | double | Grid point the provider returned (`latitude`, `longitude`) |
| `grid_elevation_m` | double | Returned model elevation |
| `grid_distance_km` | double | Haversine distance from the station, derived |
| `raw_file` | text | Raw response file name, relative path only |
| `request_url` | text | From the metadata file |
| `retrieved_at_utc` | timestamptz | From the metadata file |

Unique: (`model_id`, `location_id`, `run_init_time_utc`).

### `fact_forecast_hourly`
| Column | Type | Description |
|---|---|---|
| `run_id` | bigint FK | |
| `valid_time_utc` | timestamptz | On the hour |
| `forecast_temp_c` | numeric(5,2) | 2 m temperature. Null when the provider returned no value (for example the all-null GFS run of 2026-06-11) |

Primary key: (`run_id`, `valid_time_utc`). Hours 0 to 72 are stored. The variable is implicit:
adding another variable needs a schema change, which is out of MVP scope.

## Observation tables

### `fact_observation_hourly`
| Column | Type | Description |
|---|---|---|
| `observation_id` | bigint PK | |
| `station_id` | text FK | |
| `valid_time_utc` | timestamptz | On the hour |
| `observed_temp_c` | numeric(4,1) | Whole degrees from Meteostat |
| `observation_source` | text | Meteostat's label (`metar` for Cairo) |
| `observation_provider` | text | Meteostat |
| `observation_model_filled` | boolean | Always false; true rows are rejected |
| `observation_raw_file` | text | Relative file name |
| `observation_retrieved_at_utc` | timestamptz | Null when it was not recorded at download (the existing Cairo file) |

Unique: (`station_id`, `valid_time_utc`, `observation_source`). Missing hours have no row; they
are never filled.

### `observation_review`
Evidence-backed decisions about individual observation hours (replaces the two Stage 3 config
files in the database; the files stay as the source).

| Column | Type | Description |
|---|---|---|
| `station_id` | text FK | |
| `valid_time_utc` | timestamptz | |
| `decision` | text | `exclude` or `keep` |
| `meteostat_temp_c`, `archive_temp_c` | numeric | Values compared |
| `reason`, `evidence` | text | Why, and the raw report or neighbours supporting it |

Primary key: (`station_id`, `valid_time_utc`). Excluded observations stay in
`fact_observation_hourly`; they are removed from verification by a join, not deleted.

## Verification

### `fact_forecast_verification`
One row per forecast hour with an eligible observation (lead 1 to 72).

| Column | Type | Description |
|---|---|---|
| `run_id`, `valid_time_utc` | | Forecast reference |
| `observation_id` | bigint FK | Observation used |
| `lead_hours` | smallint | `valid_time_utc - run_init_time_utc` in hours |
| `horizon` | text | `001-024h`, `025-048h`, `049-072h` (the metric horizons) |
| `forecast_temp_c`, `observed_temp_c` | numeric | |
| `error_c` | numeric | Forecast minus observation |
| `is_initialization_hour` | boolean | Lead 0; excluded from scoring |

Note: Stage 2 `lead_window` (`00-23h`, `24-47h`, `48-71h`) is a matching-stage label and differs
from the metric `horizon`. Metrics always use `horizon`.

The **common sample** is a view: only (location, run date, valid time) combinations where both
models have a forecast and an observation.

## Operations

### `station_validation_result`
| Column | Type | Description |
|---|---|---|
| `location_id` | text FK | |
| `gate` | text | G1 to G8 |
| `measured_value` | text | What was measured |
| `threshold` | text | Pre-registered threshold |
| `passed` | boolean | |
| `checked_at_utc` | timestamptz | |
| `report_file` | text | Relative path |

### `etl_run_log`
| Column | Type | Description |
|---|---|---|
| `etl_run_id` | bigint PK | |
| `step` | text | For example `forecast_ingest`, `observation_ingest`, `validation` |
| `location_id` | text | Null for cross-location steps |
| `started_at_utc`, `finished_at_utc` | timestamptz | |
| `status` | text | `success`, `partial`, `failed` |
| `rows_read`, `rows_written`, `requests_failed` | integer | |
| `error_message` | text | |

## Metric definitions (per location, model, horizon)

| Metric | Definition |
|---|---|
| `n_pairs` | Number of common-sample forecast-observation pairs |
| MAE | Mean of absolute `error_c` |
| RMSE | Square root of the mean of squared `error_c` |
| Bias | Mean of `error_c` (positive means warm forecast) |
| Median AE, P90 AE | Median and 90th percentile of absolute `error_c` |
| MAE difference | MAE(ECMWF) minus MAE(GFS); negative favours ECMWF. Paired week-block bootstrap, 5,000 resamples, seed 0 |
| Macro average (only if shown) | Equal weight across validated locations: mean of MAE, mean of bias, square root of mean of MSE. Always labelled, with the number of locations |

## Rules

- No absolute local paths in any dataset or table; relative file names only.
- Local hour for the daily cycle uses `Africa/Cairo` (UTC+3 in summer, UTC+2 otherwise); the
  daily cycle is slightly blurred across the DST change.
- Every value is traceable to a raw file through `raw_file` or `observation_raw_file`.
