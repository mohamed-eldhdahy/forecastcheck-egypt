# ForecastCheck Egypt: Project Specification

Status: **draft for review** (Stage 4, revision 2: multi-city scope). Nothing here is implemented.
Revision 2 replaces the single-station scope (Cairo only) with a configuration-driven,
multi-city scope. Cairo remains the frozen benchmark.

## 1. Purpose

Measure how accurate archived global weather-model forecasts are for Egyptian cities, by
model, forecast horizon and location, by checking each forecast against station observations.

Questions the product answers:
1. How large are the 2 m temperature errors of ECMWF IFS and GFS at each location?
2. How does error change with forecast horizon, month and time of day?
3. Which model has the lower error at each location, and is the difference larger than noise?
4. How do locations compare with each other?

Not in scope: producing forecasts, current or upcoming forecast views, other variables,
other models, commercial use, safety-critical use.

## 2. Frozen decisions

| Item | Decision |
|---|---|
| Models | `ecmwf_ifs`, `gfs_global` (Open-Meteo Single Runs API) |
| Variable | 2 m temperature only |
| Initialization | 00 UTC, one run per day |
| Horizons | 1 to 24 h, 25 to 48 h, 49 to 72 h (lead hour 0 is stored but never scored) |
| Run window | 2026-04-02 to 2026-12-12 (GFS archive starts 2026-04-02), observations to 2026-12-15 |
| Observations | Meteostat hourly, `model=False`; no model-filled values; no gap filling |
| Refresh | Manual command; no claim of continuous updating |
| Database | PostgreSQL, local (Docker) during development |
| Dashboard | Power BI Desktop (`.pbix` plus screenshots; no published link assumed) |
| Licensing | Non-commercial portfolio project; Open-Meteo CC BY 4.0 attribution in README and dashboard footer |

Unchanged from Stage 3. Revision 2 changes only the location scope.

## 3. Location scope

The pipeline is **configuration-driven**: a location is a row in `configs/cities.yaml`, not a
code branch. Adding or removing a city must not need a code change.

| location_id | City | Station | ICAO | Status |
|---|---|---|---|---|
| `cairo` | Cairo International Airport | Meteostat 62366 | HECA | **Benchmark**, validated in Stages 1 to 3 |
| `alexandria` | Alexandria / Nouzha | Meteostat 62318 | HEAX | Candidate, not approved |
| `luxor` | Luxor | Meteostat 62405 | HELX | Candidate, not approved |
| `hurghada` | Hurghada | Meteostat 62463 | HEGN | Candidate, not approved |

The identifiers above were supplied as candidates. They have **not** been verified against
Meteostat metadata yet; that is the first step of station validation (section 6).

Location lifecycle: `candidate` -> `validated` (passes every gate in section 6 and is approved
by the project owner) or `rejected` (fails a gate; kept in the repository as a documented
rejection). Only `benchmark` and `validated` locations appear in the database analytical layer
and the dashboard.

If fewer than two locations (Cairo plus at least one) pass, the MVP stays single-city and this
specification is narrowed explicitly. A failed city is not rescued by loosening thresholds.

Cities are stations, not regions. All results are labelled "station: <name>", and no claim is
made about Egypt as a whole.

## 4. The Cairo benchmark

The Stage 3 Cairo results are **frozen**:

- `reports/initial_analysis/*`, `reports/figures/*`, `reports/matching/*`, the outlier
  investigation and `configs/observation_exclusions.csv` / `observation_reviewed_kept.csv`
  are not edited by any later stage.
- Recommended: tag the commit that closes Stage 3 (`stage3-cairo-benchmark`) so the frozen
  state is recoverable.
- The database-backed pipeline (Stages 6 to 8) must **reproduce** the Cairo Stage 3 metrics
  (`model_metrics.csv`, with the documented exclusion applied) to within rounding. A mismatch is
  a pipeline bug until proven otherwise.
- Cairo is run through the same station-validation checks as the candidates and acts as the
  control: if a check says Cairo fails, the check is wrong or Cairo is wrong, and either way it
  is investigated before any new city is judged.

## 5. Features and acceptance criteria

| ID | Feature | Reason | Acceptance criterion |
|---|---|---|---|
| F1 | Location registry (`configs/cities.yaml`) | Multi-city without code edits | A location is added by editing the file only; invalid entries (missing station, duplicate id, bad coordinates) stop the run with a clear message |
| F2 | Station validation gate | New cities must meet Cairo's bar | One report per candidate in `reports/station_validation/`, every check in section 6 shown with value, threshold and pass/fail; status in the registry matches the report |
| F3 | Per-location ingestion | Same data for every location | Forecast and observation raw files are stored per location, never overwritten, with request metadata and retrieval time |
| F4 | Per-location matching | Fair, comparable errors | Same rules as `matching_methodology.md`: exact UTC hour, no interpolation, unmatched kept and counted, duplicates stop the run |
| F5 | Location-level metrics | Core product value | MAE, RMSE, bias, median AE, P90 AE and `n_pairs` per location x model x horizon, on the common sample (both models and an observation present) |
| F6 | Model comparison per location | Is the gap real? | MAE(ECMWF) minus MAE(GFS) with a paired week-block bootstrap interval (5,000 resamples, seed 0) per location and horizon |
| F7 | City comparison | Multi-city value | Table and chart of per-location metrics side by side with `n_pairs`; any aggregate follows section 7 |
| F8 | Time-of-day and monthly views | Errors have a daily and seasonal cycle | Per location, by Africa/Cairo local hour and by month, with sample sizes |
| F9 | Data-quality and exclusion record | Trust | Every excluded or reviewed observation is listed with evidence; nothing is removed automatically |
| F10 | Power BI report | Presentation | Location selector, filters, pages as in section 8; figures equal the SQL views |
| F11 | Reproducibility | Engineering discipline | Re-running ingestion creates no duplicate rows; tests pass in CI; Cairo benchmark reproduced |

## 6. Station-validation requirement

Every new location must pass **all** gates below before it is included, using the same code
path and thresholds as Cairo. Cairo is run through the same checks as the control.

Thresholds are fixed **now**, before any candidate data is looked at. They can change only by
a new decision record that states what changed and why, and the change applies to Cairo too.
Cairo reference values come from the Stage 1 to 3 reports.

The station inventory's published hourly date range is **not evidence** of coverage. Every
gate uses data actually retrieved for the evaluation period.

| Gate | Check | Method | Pass threshold (Cairo reference) |
|---|---|---|---|
| G1 | Metadata and coordinates | Look up the station ID; record name, country, ICAO, latitude, longitude, elevation | ID resolves to the expected airport in Egypt; ICAO matches; all fields present. Station coordinates become the requested forecast coordinates |
| G2 | Hourly availability (actual) | Retrieve hourly temperature for 2026-04-02 to 2026-12-15 with `model=False`, save the raw response and retrieval time | Data returned for the window; first and last valid observation times reported |
| G3 | Observation source classes | Count rows by `temp_source` label | No model-derived label among used rows; any such rows are dropped and counted as missing. Every label seen is listed and explained (Cairo: all `metar`) |
| G4 | Missing values and completeness | Share of expected hours present, by month; longest gap | At least 95% of hours present overall (Cairo 97.3%); every full calendar month at least 90% (Cairo lowest 91%); longest gap at most 72 h. December is partial and reported separately |
| G5 | Value plausibility | Range check, adjacent-hour jump check, resolution check | All values within -10 to 55 C; every hour with an adjacent-hour jump of 6 C or more, or a Stage 3 outlier flag, is reviewed with evidence and recorded; no automatic removal |
| G6 | Timestamp and convention check | Compare against the IEM METAR archive for the station's ICAO over the whole window at shifts of -1, 0 and +1 h; check no shift around Egypt's DST changeovers (late April, late October); confirm on-the-hour UTC, no duplicates | Zero shift has the highest agreement; at least 99% of overlapping hours within 1 C (Cairo 99.7%); no duplicate or off-hour timestamps. The archive is a check only and never fills data |
| G7 | Station to model-grid distance | One Open-Meteo call per model at the station coordinates; compare returned grid latitude, longitude and elevation | Haversine distance at most 10 km for both models (Cairo about 3.7 km); station minus grid elevation at most 100 m in absolute value. Coastal locations also note the land or sea setting as a limitation |
| G8 | Common evaluation period | After the forecast pull for that location | At least 95% of 00 UTC runs from 2026-04-02 to 2026-12-12 retrieved and non-empty for both models; at least 95% of forecast hours matched to an observation (Cairo 97.2%) |

Each failed gate is recorded and the location is `rejected`. A near miss is not waived.

### Order of work (keeps API use small)

1. **V0** Tag the Cairo benchmark.
2. **V1** Gates G1 to G6 for all four stations including the Cairo control. Meteostat and IEM only.
3. **V2** Gate G7 for stations that passed V1 (one request per model per city).
4. **V3** Pull the 00 UTC forecast runs only for stations that passed V2, then check G8.
5. **V4** Owner reviews each report and sets the status in the registry.

Request volume: Cairo took 510 forecast requests (255 runs x 2 models). Each additional
validated city adds about the same, so at most about 1,530 more. That is inside the documented
free limits, but the client must stay throttled. Whether one request can serve several
coordinates, and how the provider counts it, is **not assumed** and is checked in Stage 5.

### Risks to check, not conclusions

- Airports with limited operations can publish fewer reports, especially at night. G4 measures this.
- Coastal cells (Alexandria, Hurghada) can mix land and sea, so a small distance may still be a
  poor representation. G7 reports elevation and the limitation, but cannot fully settle it.
- Observations are whole degrees, so small differences between models need care.
- Meteostat or the airport may have changed reporting during the window.

## 7. Metrics and aggregation rules

Per location, per model, per horizon, on the common sample: MAE, RMSE, bias
(forecast minus observation), median AE, P90 AE and `n_pairs`. Definitions are identical to
Stage 3.

Rules for combining locations:

1. **Location-level metrics are primary.** Every chart or table that shows an accuracy number
   shows it for a named location, with `n_pairs`.
2. **No unlabelled overall metric.** No number is described as an "Egypt" or "all cities" result.
3. **Pooling pairs is not used.** Pooling every matched pair would weight a city by how many
   observations it happens to have, so a city with more gaps would count less. That would be an
   accident of data completeness, not a design choice.
4. If a combined figure is shown, it is the **equal-weight (macro) average across validated
   locations**, labelled as such with the number of locations:
   - MAE: mean of the location MAEs.
   - Bias: mean of the location biases (signed biases can cancel; the page says so).
   - RMSE: square root of the mean of the location mean-squared errors.
   Any other weighting (population, area, number of observations) needs a decision record first.
5. **No cross-location significance claims in the MVP.** Locations are spatially correlated and
   not independent samples. Bootstrap intervals are per location only.
6. A city comparison uses the same run dates, horizons and model definitions. Differences
   between cities mix climate, terrain, coast effects and station quality, and the page says so.

## 8. Power BI report

Source: SQL analytical views only (no logic hidden in DAX beyond formatting and selection).

| Element | Specification |
|---|---|
| Location selector | Single-select slicer; default Cairo; lists only `benchmark` and `validated` locations. Single-select prevents a silent pooled metric |
| Other filters | Model, horizon, month, local hour (Africa/Cairo) |
| Page 1, Location overview | MAE, RMSE, bias by model and horizon for the selected location, with `n_pairs`; ECMWF minus GFS difference with its interval |
| Page 2, City comparison | Matrix of MAE, RMSE and bias by location x model x horizon with `n_pairs`; bar chart of MAE by location; optional macro-average row, labelled per section 7 |
| Page 3, Daily and seasonal cycle | Bias and MAE by local hour and by month for the selected location |
| Page 4, Data quality and method | Station-validation summary per location, exclusions and reviewed hours, sample sizes, limitations, attribution |

All figures must be equal to the corresponding SQL view results. Footer: Open-Meteo (CC BY 4.0)
and Meteostat attribution, non-commercial use, station-level results only.

## 9. Engineering scope

- **Layers:** raw (as received), staging (normalized, UTC, validated), analytical (matched
  records and metric views). See `architecture.md`.
- **Idempotency:** natural-key unique constraints and upserts; re-running a load changes nothing.
  Old forecast runs are never overwritten by newer values.
- **Logging and errors:** every ingestion run is logged (status, counts, duration, errors).
  Failed requests are recorded, never saved as data. Duplicate keys, off-hour times and
  negative lead times stop the run (as in Stage 2).
- **Data-quality checks:** the section 6 checks, reused as pipeline checks, plus the Stage 3
  outlier protocol. Failure behaviour: a failing check on a location blocks that location's
  load and is reported; other locations are unaffected.
- **Tests:** unit tests for matching, metrics, location config validation and each quality
  check; a Cairo benchmark reproduction test; CI runs the tests (no database persistence in CI).
- **Persistence:** local PostgreSQL. A hosted database is not selected. Manual refresh means the
  README says "reproducible pipeline, refreshed on demand".

## 10. Open items before the scope freeze

- Station validation V1 to V4 (section 6) for the three candidates and the Cairo control.
- Open-Meteo terms check before any public deployment (non-commercial free tier).
- Stage 1 audit follow-ups: Cairo station metadata verification (blueprint box still unticked),
  3 of 72 hours that failed the Stage 1 timestamp check, 13 hours with 2 to 5 C
  Meteostat-vs-archive differences not yet reviewed.
- README update with the final problem statement and verified sources (after validation).

Stage 5 does not start until this specification is approved and the validation outcome is recorded.
