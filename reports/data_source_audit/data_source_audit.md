# Data Source Audit: Stage 1 (16 December 2026)

## Decision: GO (Cairo, temperature, ECMWF + GFS)

| Item | Result |
|---|---|
| Forecasts | Open-Meteo Single Runs, `ecmwf_ifs` and `gfs_global` (details in `open_meteo_audit.md`) |
| Observations | Meteostat station 62366, `model=False`, meteostat 2.3.2 |
| Common window | From 2026-04-02 (GFS limit). Observations checked to 2026-12-15 |
| Units | °C, UTC |

## Meteostat findings (2026-04-02 to 2026-12-15)

- Coverage: 6023 of 6192 hours (97.3%). No duplicate timestamps. Range 3 to 41 °C.
- Source: all values labelled `metar`.
- Model filter: with model data allowed, all 6192 hours are filled; with `model=False`, 6023.
- All temperatures are whole degrees (up to 0.5 °C rounding).
- Monthly coverage: 91.0% (November) to 100% (June, July).

## Timestamp check

Compared with Iowa State (IEM) METAR archive for HECA, 2 to 4 April 2026:
no shift matched 69 of 72 hours; a shift of one hour either way matched 30.
Meteostat's hourly value corresponds to the report issued on the hour.

## Licensing

- Open-Meteo free tier: non-commercial only, CC BY 4.0. Review terms before public deployment or promotion.
- Meteostat: CC BY 4.0, attribute Meteostat and its data providers.
- Raw data stays out of GitHub.

## Open items (not blocking local work)

- [ ] 3 of 72 timestamp-check hours did not match; cause not examined.
- [ ] Timestamp check covered 3 days only.
- [ ] Station metadata (coordinates, elevation) not yet re-verified from Meteostat.
- [ ] Missing hours by time of day not fully reviewed.
- [ ] Luxor and Hurghada not probed (needed only before expansion).
- [ ] Missing forecast runs to be counted during backfill.
