# Matching Methodology

1. All timestamps are UTC.
2. Forecasts: Open-Meteo Single Runs, 00 UTC runs, hours 0 to 71.
3. Observations: Meteostat station 62366, `model=False`.
4. `lead_hours = valid_time - run_init_time` is the authoritative lead time.
   `lead_window` groups it as 00-23h, 24-47h and 48-71h. Lead hour 0 is the value at
   initialization (`is_initialization_hour`), so the 00-23h window is not a 24-hour-ahead
   forecast. The current data has no lead hour 72.
5. Join on the exact UTC hour. No rounding, interpolation or filling.
6. Unmatched forecasts are kept and counted.
7. `error = forecast - observation`.
8. Duplicate keys, off-hour timestamps and negative lead times stop the run.

## Observation provenance

Matched rows carry `station_id`, `observation_provider` (Meteostat), `observation_source`
(as Meteostat labels it, `metar`), `observation_model_filled`, `observation_raw_file` and
`observation_retrieved_at_utc`. The retrieval time is empty when it was not recorded at
download.

## Limits

- The code cannot detect a whole-hour shift in a source. That was checked against the
  IEM METAR archive (see the data source audit).
- A forecast is for a grid point about 3.7 km from the station.
- Observations are whole degrees.
