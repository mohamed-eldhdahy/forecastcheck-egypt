# Outlier Investigation: largest forecast errors

Scope: the common sample before exclusions (17781 pairs per model, lead hours 1 to 72).
The largest absolute error is 28.5 C. The 20 records below cover 8 distinct valid hour(s), because both models and several runs are judged against the same observation.

## Counts of large errors (absolute error above the threshold)

| Model | > 5 C | > 10 C | > 15 C | > 20 C | Pairs |
|---|---|---|---|---|---|
| ecmwf_ifs | 34 | 3 | 3 | 3 | 17781 |
| gfs_global | 64 | 3 | 3 | 3 | 17781 |

## The 20 largest errors

| Rank | Model | Run | Valid time (UTC) | Lead h | Forecast | Observed | Error | Classification |
|---|---|---|---|---|---|---|---|---|
| 1 | ecmwf_ifs | 2026-09-01 | 2026-09-03 18:00 | 66 | 31.5 | 3.0 | +28.5 | possible anomaly (observation) |
| 2 | ecmwf_ifs | 2026-09-02 | 2026-09-03 18:00 | 42 | 31.3 | 3.0 | +28.3 | possible anomaly (observation) |
| 3 | ecmwf_ifs | 2026-09-03 | 2026-09-03 18:00 | 18 | 31.1 | 3.0 | +28.1 | possible anomaly (observation) |
| 4 | gfs_global | 2026-09-01 | 2026-09-03 18:00 | 66 | 29.6 | 3.0 | +26.6 | possible anomaly (observation) |
| 5 | gfs_global | 2026-09-02 | 2026-09-03 18:00 | 42 | 29.6 | 3.0 | +26.6 | possible anomaly (observation) |
| 6 | gfs_global | 2026-09-03 | 2026-09-03 18:00 | 18 | 29.6 | 3.0 | +26.6 | possible anomaly (observation) |
| 7 | ecmwf_ifs | 2026-08-25 | 2026-08-26 12:00 | 36 | 41.2 | 32.0 | +9.2 | unresolved |
| 8 | ecmwf_ifs | 2026-08-26 | 2026-08-26 12:00 | 12 | 41.0 | 32.0 | +9.0 | unresolved |
| 9 | gfs_global | 2026-08-24 | 2026-08-26 12:00 | 60 | 41.0 | 32.0 | +9.0 | unresolved |
| 10 | ecmwf_ifs | 2026-08-24 | 2026-08-26 12:00 | 60 | 40.9 | 32.0 | +8.9 | unresolved |
| 11 | gfs_global | 2026-08-25 | 2026-08-26 12:00 | 36 | 40.6 | 32.0 | +8.6 | unresolved |
| 12 | gfs_global | 2026-08-26 | 2026-08-26 12:00 | 12 | 40.6 | 32.0 | +8.6 | unresolved |
| 13 | gfs_global | 2026-05-01 | 2026-05-02 16:00 | 40 | 22.8 | 31.0 | -8.2 | possible anomaly (forecast) |
| 14 | ecmwf_ifs | 2026-05-17 | 2026-05-18 16:00 | 40 | 39.5 | 32.0 | +7.5 | unresolved |
| 15 | ecmwf_ifs | 2026-09-24 | 2026-09-25 15:00 | 39 | 32.7 | 26.0 | +6.7 | unresolved |
| 16 | gfs_global | 2026-09-23 | 2026-09-25 15:00 | 63 | 32.5 | 26.0 | +6.5 | unresolved |
| 17 | gfs_global | 2026-04-25 | 2026-04-25 18:00 | 18 | 24.6 | 31.0 | -6.4 | unresolved |
| 18 | gfs_global | 2026-07-24 | 2026-07-26 15:00 | 63 | 37.4 | 31.0 | +6.4 | valid |
| 19 | gfs_global | 2026-04-25 | 2026-04-25 19:00 | 19 | 22.9 | 29.0 | -6.1 | unresolved |
| 20 | ecmwf_ifs | 2026-05-02 | 2026-05-02 16:00 | 16 | 25.0 | 31.0 | -6.0 | valid |

Full detail, with file references and evidence columns: `top_20_extreme_errors.csv`.

## Largest discrepancy, traced to the original files

- Record: ecmwf_ifs, run 2026-09-01 00:00 UTC, valid 2026-09-03 18:00 UTC, lead 66 h.
- Forecast 31.5 C, observed 3.0 C, error +28.5 C.
- Forecast file `full_ecmwf_ifs_20260901T0000.json`; request: https://single-runs-api.open-meteo.com/v1/forecast?latitude=30.1333&longitude=31.4&hourly=temperature_2m&models=ecmwf_ifs&run=2026-09-01T00%3A00&forecast_days=4&timezone=UTC; retrieved 2026-12-17T13:19:08.193604+00:00.
- Forecast values around that hour in the raw file (hour offset: C): -3: 36.8, -2: 35.8, -1: 33.4, +0: 31.5, +1: 30.0, +2: 28.9, +3: 27.7.
- Observation file `cairo_62366_obs_20260402_20261215.csv`; Meteostat rows around that hour (UTC):
```
                     temp temp_source
time                                 
2026-09-03 15:00:00  35.0       metar
2026-09-03 16:00:00  34.0       metar
2026-09-03 17:00:00  33.0       metar
2026-09-03 18:00:00   3.0       metar
2026-09-03 19:00:00  30.0       metar
2026-09-03 20:00:00  29.0       metar
2026-09-03 21:00:00  28.0       metar
```
- Other model, same run and hour: forecast 29.6 C (error +26.6 C).
- Independent METAR archive (IEM, HECA) at that hour: 33.0 C; report: HECA 031800Z 01009KT 6000 NSC 33/14 Q1009.
- Checks: lead hours equal valid time minus run time: pass; forecast value equals the raw JSON value: pass; forecast units are degrees C: pass; observation equals the raw CSV value: pass; one raw observation row at this timestamp: pass; station is 62366: pass; observation source is metar: pass; observation not model-filled: pass.

## How records were classified

These are screening rules, not proof. A real fast-moving weather change can also trip them.

- **Possible anomaly (observation):** Meteostat differs from the independent METAR archive by 1 C or more; or the observation is 6 C or more from the median of the two hours either side, both models agree within 3 C, and no independent record confirms it.
- **Possible anomaly (forecast):** the two models differ by 8 C or more and the observation fits its adjacent hours.
- **Valid:** the observation fits its adjacent hours (under 3 C), matches the independent archive (under 1 C), and both models missed in the same direction by more than 5 C.
- **Unresolved:** anything else, including hours with no independent record.

Result for the 20 records:

- unresolved: 11
- possible anomaly (observation): 6
- valid: 2
- possible anomaly (forecast): 1

Unresolved ranks: 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 19.

## Meteostat versus the independent archive, all hours present in both

- hours compared: 5981
- identical: 5853
- within 1 C: 5965
- 2 C or more: 16
- 5 C or more: 3

Hours that differ by 5 C or more:

- 2026-04-23 08:00 UTC: Meteostat 26 C, archive 16 C
- 2026-08-29 12:00 UTC: Meteostat 37 C, archive 26 C
- 2026-09-03 18:00 UTC: Meteostat 3 C, archive 33 C

Reviewed and kept (the archive report is the outlier, not Meteostat):

- 2026-04-23 08:00 UTC: Meteostat 26 C, archive 16 C. The archive's 08:00 report is the outlier; Meteostat's value is consistent. The archive report HECA 230800Z 04007KT CAVOK 16/M02 Q1013 (no NOSIG) sits between reports of 25 C (07:30) and 26 C (08:30). Meteostat hourly values are 24, 26, 27 C. Forecasts for this hour are 23.5 to 26.2 C.
- 2026-08-29 12:00 UTC: Meteostat 37 C, archive 26 C. The archive's 12:00 report is the outlier; Meteostat's value is consistent. The archive report HECA 291200Z 31008KT CAVOK 26/16 Q1009 (no NOSIG) sits between reports of 37 C (11:30) and 36 C (12:30), and its pressure differs from them (Q1009 against Q1005). Meteostat hourly values are 36, 37, 36 C. Forecasts for this hour are 37.5 to 38.6 C.

Hours that are neither excluded nor reviewed: none.

## Treatment

Records are excluded only through `configs/observation_exclusions.csv`, each with its evidence. Nothing is removed automatically.

- 2026-09-03 18:00 UTC, station 62366: Meteostat shows 3.0 C. Meteostat value contradicted by the raw METAR report. The raw METAR HECA 031800Z 01009KT 6000 NSC 33/14 Q1009 (IEM archive) reports 33 C. Adjacent Meteostat hours are 33 C (17:00) and 30 C (19:00). Both models forecast about 30 C.

The excluded observation removes 6 forecast pairs from the metrics (both models, several runs). Compared with the sample before exclusions, MAE changes by at most 0.005 C, RMSE by at most 0.041 C and bias by at most 0.005 C in any model/horizon cell.

Flagged as possible observation anomalies but kept in the metrics: none. Records classified as valid, unresolved or as possible forecast anomalies remain in the metrics, because nothing found shows a data error in them.

## Limits of this check

- The independent archive carries the same underlying METAR reports, so it can show that a value was transcribed wrongly, not that the airport thermometer was right.
- Only the 20 largest errors were examined. Counts above show how many records exceed each threshold.
