# Matching Methodology

1. All timestamps are UTC.
2. Forecasts: Open-Meteo Single Runs, 00 UTC runs, hours 0 to 71.
3. Observations: Meteostat station 62366, `model=False`.
4. `lead_hours = valid_time - run_init_time`; Day 1 = hours 0-23, Day 2 = 24-47, Day 3 = 48-71.
5. Join on the exact UTC hour. No rounding, interpolation or filling.
6. Unmatched forecasts are kept and counted.
7. `error = forecast - observation`.
8. Duplicate keys, off-hour timestamps and negative lead times stop the run.

## Limits

- The code cannot detect a whole-hour shift in a source. That was checked against the
  IEM METAR archive (see the data source audit).
- A forecast is for a grid point about 3.7 km from the station.
- Observations are whole degrees.
