# Initial Forecast Analysis: Cairo airport (station 62366)

## Setup

- Forecasts: ECMWF IFS (`ecmwf_ifs`) and GFS Global (`gfs_global`) via Open-Meteo Single Runs, 00 UTC runs.
- Observations: Meteostat hourly temperature, METAR only (`model=False`).
- Period: valid times 2026-04-02 to 2026-12-15; 254 run dates.
- Sample: only hours where both models and the station have a value. 17781 pairs per model. Lead hour 0 is excluded.
- error = forecast - observation. Positive bias means the forecast was too warm.

## Results

| Model | Horizon | n | MAE | RMSE | Bias | Median AE | P90 AE |
|---|---|---|---|---|---|---|---|
| ecmwf_ifs | 001-024h | 5927 | 1.29 | 1.66 | +0.25 | 1.10 | 2.70 |
| ecmwf_ifs | 025-048h | 5927 | 1.32 | 1.70 | +0.34 | 1.10 | 2.80 |
| ecmwf_ifs | 049-072h | 5927 | 1.37 | 1.76 | +0.37 | 1.10 | 2.90 |
| gfs_global | 001-024h | 5927 | 1.12 | 1.50 | +0.16 | 0.90 | 2.40 |
| gfs_global | 025-048h | 5927 | 1.17 | 1.56 | +0.20 | 0.90 | 2.60 |
| gfs_global | 049-072h | 5927 | 1.21 | 1.63 | +0.23 | 0.90 | 2.70 |

MAE difference, ECMWF minus GFS (negative would mean ECMWF is lower). Intervals are 95%, from a week-block bootstrap on paired hours:

| Horizon | Difference (C) | 95% interval | n |
|---|---|---|---|
| 001-024h | +0.17 | [+0.12, +0.24] | 5927 |
| 025-048h | +0.15 | [+0.09, +0.21] | 5927 |
| 049-072h | +0.15 | [+0.09, +0.22] | 5927 |

## What the data shows

1. **Average error by horizon:** 001-024h: GFS lower; 025-048h: GFS lower; 049-072h: GFS lower (95% intervals above).
2. **Change in MAE from 001-024h to 049-072h:** ECMWF +0.07 C, GFS +0.09 C. We did not test whether this change is meaningful.
3. **Bias changes through the day** (positive = too warm). ECMWF bias ranges from -1.49 C (hour 06 Cairo time) to +1.96 C (hour 15); GFS from -0.92 C (hour 22) to +1.98 C (hour 17).
4. **The overall gap depends on the time of day.** ECMWF had the lower MAE at Cairo hours 00, 01, 09, 10, 16, 17, 18, 21, 22, 23; GFS at hours 02, 03, 04, 05, 06, 07, 08, 11, 12, 13, 14, 15, 19, 20.
5. **It also depends on the month.** ECMWF had the lower MAE in 2026-11.

Charts: `reports/figures/` (error_distributions, error_by_hour, mae_by_month, mae_difference_by_horizon).
Tables: `model_metrics.csv`, `error_by_cairo_hour.csv`, `error_by_month.csv`.

## What we can and cannot conclude

- For this station, these runs and this period, GFS values as delivered by Open-Meteo were closer to the observations on average.
- We cannot say GFS is the better model in general, for other cities, other run times or other seasons.
- The comparison includes Open-Meteo's processing and a grid point about 3.7 km from the station, not only the raw models.
- Observations are whole degrees, and one airport station is a proxy for the city.
- Hours are in Cairo clock time, which switches between UTC+3 (summer) and UTC+2, so the daily cycle is slightly blurred.
- The causes of the day/night biases are not investigated here.
- One GFS run (2026-06-11) is empty and excluded for both models.
