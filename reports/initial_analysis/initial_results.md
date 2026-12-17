# Initial Forecast Analysis: Cairo airport (station 62366)

## Setup

- Forecasts: ECMWF IFS (`ecmwf_ifs`) and GFS Global (`gfs_global`) via Open-Meteo Single Runs, 00 UTC runs.
- Observations: Meteostat hourly temperature, METAR only (`model=False`).
- Period: valid times 2026-04-02 to 2026-12-15; 254 run dates.
- December 2026 is a partial month: valid times run only to 2026-12-15.
- Excluded: 1 observation hour(s) with a documented data error (`configs/observation_exclusions.csv`).
- Sample: only hours where both models and the station have a value. 17778 pairs per model. Lead hour 0 is excluded.
- error = forecast - observation. Positive bias means the forecast was too warm.

## Results

| Model | Horizon | n | MAE | RMSE | Bias | Median AE | P90 AE |
|---|---|---|---|---|---|---|---|
| ecmwf_ifs | 001-024h | 5926 | 1.29 | 1.62 | +0.24 | 1.10 | 2.70 |
| ecmwf_ifs | 025-048h | 5926 | 1.32 | 1.66 | +0.34 | 1.10 | 2.80 |
| ecmwf_ifs | 049-072h | 5926 | 1.36 | 1.72 | +0.36 | 1.10 | 2.90 |
| gfs_global | 001-024h | 5926 | 1.12 | 1.46 | +0.16 | 0.90 | 2.40 |
| gfs_global | 025-048h | 5926 | 1.16 | 1.53 | +0.19 | 0.90 | 2.55 |
| gfs_global | 049-072h | 5926 | 1.21 | 1.59 | +0.22 | 0.90 | 2.70 |

MAE difference, ECMWF minus GFS (negative would mean ECMWF is lower). Intervals are 95%, from a week-block bootstrap on paired hours:

| Horizon | Difference (C) | 95% interval | n |
|---|---|---|---|
| 001-024h | +0.17 | [+0.12, +0.24] | 5926 |
| 025-048h | +0.15 | [+0.09, +0.21] | 5926 |
| 049-072h | +0.15 | [+0.09, +0.22] | 5926 |

## What the data shows

1. **Average error by horizon:** 001-024h: GFS lower; 025-048h: GFS lower; 049-072h: GFS lower (95% intervals above).
2. **Change in MAE from 001-024h to 049-072h:** ECMWF +0.07 C, GFS +0.09 C. We did not test whether this change is meaningful.
3. **Bias changes through the day** (positive = too warm). ECMWF bias ranges from -1.49 C (hour 06 Cairo time) to +1.96 C (hour 15); GFS from -0.92 C (hour 22) to +1.98 C (hour 17).
4. **The overall gap depends on the time of day.** ECMWF had the lower MAE at Cairo hours 00, 01, 09, 10, 16, 17, 18, 21, 22, 23; GFS at hours 02, 03, 04, 05, 06, 07, 08, 11, 12, 13, 14, 15, 19, 20.
5. **It also depends on the month.** ECMWF had the lower MAE in 2026-11. December 2026 is a partial month, so its figures rest on fewer hours.
6. **Extreme errors:** the largest absolute error is 9.2 C after exclusions (28.5 C before). 1 observation hour(s) listed in `configs/observation_exclusions.csv` are excluded from the metrics above; the evidence is in `outlier_investigation.md`.

## Results by month and by hour

Pairs per model are shown for every group.

| Month | ECMWF MAE | GFS MAE | Pairs per model |
|---|---|---|---|
| 2026-04 | 1.19 | 1.16 | 1923 |
| 2026-05 | 1.37 | 1.30 | 2130 |
| 2026-06 | 1.43 | 1.23 | 2088 |
| 2026-07 | 1.76 | 1.43 | 2232 |
| 2026-08 | 1.64 | 1.28 | 2226 |
| 2026-09 | 1.31 | 1.27 | 2097 |
| 2026-10 | 1.02 | 0.82 | 2181 |
| 2026-11 | 0.86 | 0.89 | 1965 |
| 2026-12 (partial) | 1.13 | 0.94 | 936 |

| Cairo hour | ECMWF MAE | GFS MAE | ECMWF bias | GFS bias | Pairs per model |
|---|---|---|---|---|---|
| 00 | 0.72 | 0.84 | -0.32 | -0.68 | 732 |
| 01 | 0.79 | 0.85 | -0.60 | -0.62 | 741 |
| 02 | 0.94 | 0.83 | -0.81 | -0.51 | 744 |
| 03 | 1.13 | 0.84 | -1.03 | -0.50 | 738 |
| 04 | 1.30 | 0.82 | -1.23 | -0.39 | 741 |
| 05 | 1.43 | 0.81 | -1.39 | -0.34 | 738 |
| 06 | 1.57 | 0.85 | -1.49 | -0.27 | 747 |
| 07 | 1.37 | 0.81 | -1.28 | -0.24 | 744 |
| 08 | 1.01 | 0.82 | -0.76 | -0.31 | 744 |
| 09 | 0.73 | 0.80 | -0.21 | -0.27 | 738 |
| 10 | 0.78 | 0.81 | +0.45 | +0.07 | 738 |
| 11 | 1.11 | 0.99 | +1.00 | +0.39 | 732 |
| 12 | 1.53 | 1.15 | +1.47 | +0.78 | 738 |
| 13 | 1.76 | 1.33 | +1.73 | +1.07 | 750 |
| 14 | 1.89 | 1.54 | +1.85 | +1.33 | 732 |
| 15 | 2.01 | 1.81 | +1.96 | +1.65 | 747 |
| 16 | 2.00 | 2.06 | +1.91 | +1.90 | 741 |
| 17 | 2.03 | 2.22 | +1.80 | +1.98 | 741 |
| 18 | 1.99 | 2.16 | +1.78 | +1.83 | 744 |
| 19 | 1.89 | 1.44 | +1.58 | +0.75 | 747 |
| 20 | 1.38 | 1.07 | +0.93 | -0.47 | 741 |
| 21 | 0.89 | 1.05 | +0.27 | -0.86 | 747 |
| 22 | 0.77 | 1.05 | +0.04 | -0.92 | 741 |
| 23 | 0.67 | 0.95 | -0.12 | -0.81 | 732 |

Charts: `reports/figures/` (error_distributions, extreme_error_view, error_by_hour, mae_by_month, mae_difference_by_horizon).
Tables: `model_metrics.csv`, `error_by_cairo_hour.csv`, `error_by_month.csv`.

## What we can and cannot conclude

- For this station, these runs and this period, GFS values as delivered by Open-Meteo were closer to the observations on average.
- We cannot say GFS is the better model in general, for other cities, other run times or other seasons.
- The comparison includes Open-Meteo's processing and a grid point about 3.7 km from the station, not only the raw models.
- Observations are whole degrees, and one airport station is a proxy for the city.
- Hours are in Cairo clock time, which switches between UTC+3 (summer) and UTC+2, so the daily cycle is slightly blurred.
- The causes of the day/night biases are not investigated here.
- One GFS run (2026-06-11) is empty and excluded for both models.
