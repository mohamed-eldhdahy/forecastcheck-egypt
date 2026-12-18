ForecastCheck Egypt — Project Blueprint & Execution Plan
Document status: Working blueprint  
Prepared: 16 December 2026  
Project type: API-driven weather intelligence, forecast verification, and analytics  
Primary portfolio direction: Data Analytics / BI with a practical data-engineering backbone  
Working title: `ForecastCheck Egypt`  
Initial pilot location: Cairo International Airport station  
No fixed deadlines: Work is organized into stages and sessions, not calendar dates.
---
0. How to use this document
This is the project guide and work tracker. It deliberately separates:
The project idea and intended final product — what we are trying to build.
The provisional repository scaffold — just enough structure to work safely in an environment and audit the sources.
The feasibility stages — verify sources, match forecasts to observations, and produce initial results.
The final specification gate — only after evidence from the feasibility work do we freeze the production scope and architecture.
The implementation stages — build the repeatable pipeline, database, analysis, dashboard, and public demonstration.
Important working rule
Do not treat the proposed architecture, station list, or model list as proven just because they appear in this document. They are candidates to validate. The data audit is allowed to change the plan.
The first repository structure is intentionally provisional. Create it now so that the audit is reproducible and organized. Do not build the full database, scheduler, dashboard, or deployment before the feasibility gates pass.
Progress tracking
Tick the checkboxes as each deliverable is completed. A stage is complete when its deliverables and exit criteria are satisfied, not when a course, notebook, or coding session is finished.
---
1. Project direction
1.1 The idea
ForecastCheck Egypt is a continuously updated weather intelligence and forecast-verification project for selected Egyptian cities.
It has two connected purposes:
Weather intelligence: show current and upcoming weather forecasts for selected locations in Egypt.
Forecast verification: compare archived model predictions with independent weather-station observations to measure how accurate those predictions actually were.
The core idea is not to build another weather app that repeats a forecast from an API. The differentiator is that the project investigates the reliability of the forecasts themselves.
1.2 Main research question
> **How accurately do selected global weather models predict near-surface temperature across selected Egyptian locations, and how does their performance change with forecast lead time, location, and season?**
This question is specific enough to measure, but broad enough to support useful analytical extensions.
Supporting questions
Which model has the lowest temperature forecast error over the same evaluation period?
How does error change between 24-hour, 48-hour, and 72-hour forecast horizons?
Does model performance differ between Cairo and other Egyptian locations?
Does performance vary by month or season?
Does a model systematically overestimate or underestimate observed temperatures?
Are there particular hours of the day when forecasts are less accurate?
Does a simple, transparent statistical correction improve performance on a later, unseen period?
The project must not claim that these questions have never been studied anywhere. The original contribution is the project’s defined Egypt-focused comparison, source selection, reproducible pipeline, evaluation method, and findings.
1.3 Why this is a strong portfolio project
The project can demonstrate several skills through one coherent problem:
API data acquisition and handling external data sources.
Python and pandas for data processing.
SQL and PostgreSQL for structured storage and analytical queries.
Time-series handling and timestamp alignment.
Data validation, provenance, and quality checks.
Descriptive and inferential statistics.
Forecast evaluation using MAE, RMSE, and bias.
Power BI for analytical communication.
Automated tests, logging, reproducibility, Docker, and CI.
Responsible interpretation of data limitations.
It is both understandable to a general LinkedIn audience ("How much should you trust the weather forecast in Egypt?") and technically interesting to a data interviewer.
1.4 Intended audiences
Public / general audience
What is the forecast for a selected Egyptian city?
How has forecast reliability looked historically?
Does forecast accuracy usually deteriorate as the lead time increases?
Technical / hiring audience
How are model runs acquired and preserved?
How are forecasts matched to observed station data?
How are missing data, time zones, duplicates, and provenance handled?
How are model comparisons made fair?
How are metrics computed and validated?
How is the pipeline made repeatable?
1.5 What the project is not
It is not an official Egyptian weather-warning service.
It is not a replacement for the Egyptian Meteorological Authority or other official warnings.
It is not initially a machine-learning weather forecasting model.
It is not a climate-change study using decades of reanalysis data.
It is not a large-scale distributed data platform.
It is not a claim that one airport station represents an entire city.
Include a clear disclaimer in any public interface: for educational and analytical purposes; not for safety-critical decisions. Follow official weather alerts.
---
2. Initial technical and data-source decisions
2.1 Forecast source: Open-Meteo
Official documentation:
Forecast API: https://open-meteo.com/en/docs
Previous Runs API: https://open-meteo.com/en/docs/previous-runs-api
Single Runs API: https://open-meteo.com/en/docs/single-runs-api
Terms: https://open-meteo.com/en/terms
Model updates: https://open-meteo.com/en/docs/model-updates
Open-Meteo is the proposed source for forecast data.
The three API products have different jobs
API product	What it provides	Intended use in this project
Forecast API	Current operational forecast, assembled from current model output	Optional public-facing upcoming weather view
Previous Runs API	Fixed lead-time fields, e.g. a prediction made 24, 48, or 72 hours before the valid time	Useful for a recent, fixed-lead-time verification sample and a simple comparison check
Single Runs API	The complete output of a specific model run, selected by its UTC initialization time	Preferred route for reproducible historical run-by-run backfill and explicit forecast-run provenance
Historical Forecast API	A continuous series made by stitching the initial hours of successive model runs	Do not use as the primary source for run-level verification because it does not preserve the full run structure
Critical archive distinction
The current Open-Meteo documentation states:
The Previous Runs API exposes fixed lead-time offsets. For example, `temperature_2m_previous_day1` is the value predicted 24 hours before the valid time; `previous_day2` is 48 hours before, and so on. Its interface exposes a rolling `past_days` selection (default one week; up to 16 days in the documented interface). Do not assume this is the right mechanism for a multi-month historical backfill without verifying the endpoint’s date-range behaviour.
The Single Runs API preserves individual model runs and accepts a `run` initialization datetime in UTC. ECMWF IFS HRES 9 km runs are archived from 14 March 2024; most other models are archived from 2 April 2026.
The Previous Runs archive documentation says most models have data from January 2024, while GFS 2 m temperature extends back to March 2021. This availability statement is not the same thing as saying every API query can request any arbitrary date range through a simple `past_days` parameter.
Project decision: Use Single Runs as the main historical backfill candidate, subject to a successful API probe. Use Previous Runs as a helpful fixed-horizon cross-check or recent rolling sample. Do not design the project around an unverified assumption about historical date-range access.
Model candidates
Start by testing two global model families:
ECMWF IFS HRES 9 km — candidate first model.
NCEP GFS Global — candidate second model.
These are candidates, not a final selection. During the audit, record the exact model identifier accepted by the API, the available initialization cycles, the earliest retrievable run, the variables returned, and any gaps.
For a fair two-model comparison, use the overlapping availability period. The Single Runs documentation indicates that ECMWF IFS HRES 9 km has earlier coverage (March 2024), while most other models have archived runs from 2 April 2026. If GFS is only available from the latter date through this endpoint, the common evaluation window must begin on 2 April 2026, not in 2024.
Do not silently compare different historical periods and call the result a fair model ranking.
Forecast variables
MVP:
`temperature_2m` (2-metre air temperature), in degrees Celsius.
Possible later additions:
Relative humidity at 2 m.
Wind speed at 10 m and wind gusts.
Precipitation / rain.
Apparent temperature.
Weather code.
Temperature is the first variable because it is continuous and makes a clear initial forecast-error investigation. Add other variables only after the temperature workflow is correct.
Forecast metadata to preserve
For every forecast value, retain as much of the following as the source returns:
Provider and model name / identifier.
Model run initialization time (UTC).
Valid forecast time (UTC).
Lead time in hours.
Requested latitude and longitude.
Returned forecast-grid latitude and longitude, if provided.
Returned grid elevation, if provided.
Variable name and unit.
Forecast value.
API request / retrieval timestamp.
Source endpoint and request parameters (without secrets).
Raw-response file reference or checksum.
Never overwrite an older forecast with a newer run. The fact that a model predicted a particular value at a particular lead time is an important historical record.
2.2 Observation source: Meteostat
Official documentation:
Main documentation: https://meteostat.net/docs
Hourly Python API: https://meteostat.net/docs/python/api/meteostat.hourly
Hourly bulk data: https://meteostat.net/docs/data/timeseries/hourly.html
Bulk data overview: https://meteostat.net/docs/data/bulk
Weather stations: https://meteostat.net/docs/data/weather-stations
Data license: https://meteostat.net/docs/license
Data quality: https://meteostat.net/docs/data/quality
Meteostat is the proposed source for station observations. It aggregates meteorological data from public providers and publishes station metadata and time series.
Candidate pilot stations
These stations were found in Meteostat’s station directory. Treat them as candidates and re-check their inventory and actual hourly coverage during the audit.
City / station	Meteostat ID	Coordinates (lat, lon)	Time zone	Published hourly coverage seen during research
Cairo International Airport	`62366`	`30.1333, 31.4000`	`Africa/Cairo`	1943-10-31 to 2026-12-06 on the station page checked
Luxor	`62405`	`25.6667, 32.7000`	`Africa/Cairo`	2000-01-01 to 2026-12-14 on the station page checked
Hurghada / Hurguada	`62463`	`27.1500, 33.7167`	`Africa/Cairo`	1990-02-15 to 2026-12-06 on the station page checked
Station inventory pages:
Cairo: https://meteostat.net/en/station/62366
Luxor: https://meteostat.net/en/station/62405
Hurghada: https://meteostat.net/en/station/62463
The inventory dates above are snapshots seen during research on 16 December 2026; they can change as Meteostat updates records. They do not guarantee that every hourly observation exists or that every field is measured.
Start with Cairo only. Luxor and Hurghada become candidates for expansion only after their actual observation density and source provenance pass the same checks.
Observation quality warning
Meteostat offers measured station observations, but some interfaces can fill gaps with statistically optimized model data. That would be a serious methodological problem if those model-filled values were used as the actual truth against which Open-Meteo forecasts are judged.
The Meteostat Python `hourly()` interface has a `model` parameter. Set `model=False` for the station-observation audit and confirm the behaviour in the installed version. Its documentation describes this parameter as controlling inclusion of forecast / reanalysis-grade model data.
The annual bulk hourly CSV files can include model data as substitutes for missing observations, but they include per-column `_source` fields. If using those files, inspect the source columns and exclude model-filled values from the verification target.
The raw real-time observations Parquet feed is regenerated every few minutes, but it is unaggregated and unvalidated, may contain multiple reports for a station/time, and has irregular observation timestamps. Do not use that raw feed as the first ground-truth source without designing deduplication and quality-control rules.
Observation metadata to preserve
Meteostat station ID.
Station name, WMO / ICAO identifiers where available.
Station latitude, longitude, elevation, and time zone.
Observation timestamp (internally UTC).
Temperature and unit.
Provider/source provenance where available.
Whether the record is a true observation or a model substitute.
Retrieval timestamp.
Any quality flags / missingness indicators available.
Licensing and attribution
Meteostat’s redistributed dataset is published under CC BY 4.0 and requires attribution to Meteostat and its meteorological data providers. The license page warns that this statement applies to data redistributed by Meteostat; if the Python library obtains data directly from an upstream weather service, check the relevant provider’s license.
Use a clear `DATA_SOURCES.md` and attribution in the README. Do not assume every underlying provider has identical terms.
2.3 Open-Meteo licensing and public deployment caveat
Open-Meteo’s free API terms currently state that free API access is for non-commercial use, with limits of fewer than 10,000 calls/day, 5,000/hour, and 600/minute, and acceptance of CC BY 4.0 licensing conditions. Its terms give educational content and non-profit apps without subscriptions or advertising as examples of non-commercial use, while commercial products and promotional activities are examples of commercial use.
This matters because a public portfolio project and a LinkedIn post are promotional in nature. Do not assume that a publicly hosted, portfolio-promoted app automatically qualifies for the free tier. Before public deployment or promotion using the free service, review the current terms or obtain confirmation / use an appropriate paid or self-hosted arrangement.
For the initial local feasibility study, keep calls modest, cache responses, respect rate limits, and include attribution.
2.4 What counts as an observation?
The project should describe Meteostat station measurements as the observational reference or station-observation proxy, not perfect ground truth.
Reasons:
A station is a point location; a model forecast represents a grid cell with finite spatial resolution.
Airport measurements may not represent all neighbourhoods in a city.
Station observations can be missing, delayed, or sourced from different providers.
Station and model measurement / aggregation conventions may differ.
Model grids and forecast versions can change over time.
These limitations are not reasons to abandon the project. They must be measured, documented, and considered when interpreting results.
---
3. Provisional repository scaffold — create this first
The user prefers to start with a folder structure so that data-source validation happens inside a real project environment. This is the recommended approach, with one condition: the structure is a feasibility scaffold, not the final production architecture.
3.1 Proposed repository name
`forecastcheck-egypt`
3.2 Provisional folder structure
Create the following structure before writing the audit notebooks or scripts:
```text
forecastcheck-egypt/
│
├── README.md
├── PROJECT_BLUEPRINT.md
├── DATA_SOURCES.md
├── pyproject.toml
├── .gitignore
├── .env.example
│
├── configs/
│   ├── cities.yaml
│   ├── models.yaml
│   └── sources.yaml
│
├── data/
│   ├── README.md
│   ├── raw/
│   │   ├── open_meteo/
│   │   └── meteostat/
│   ├── interim/
│   └── processed/
│
├── notebooks/
│   ├── 00_environment_smoke_test.ipynb
│   ├── 01_open_meteo_source_audit.ipynb
│   ├── 02_meteostat_station_audit.ipynb
│   ├── 03_forecast_observation_matching.ipynb
│   └── 04_initial_forecast_analysis.ipynb
│
├── src/
│   └── forecastcheck/
│       ├── __init__.py
│       ├── clients/
│       │   └── __init__.py
│       ├── ingestion/
│       │   └── __init__.py
│       ├── validation/
│       │   └── __init__.py
│       ├── matching/
│       │   └── __init__.py
│       ├── analytics/
│       │   └── __init__.py
│       └── utils/
│           └── __init__.py
│
├── scripts/
│
├── tests/
│   └── __init__.py
│
├── reports/
│   ├── data_source_audit/
│   ├── matching/
│   ├── initial_analysis/
│   └── figures/
│
├── logs/
│
└── .github/
    └── workflows/
```
Folder responsibilities
Path	Purpose
`configs/`	Location, model, and source settings; avoid hard-coding these in notebooks
`data/raw/`	Unmodified source responses or source extracts, organized by provider and retrieval date
`data/interim/`	Cleaned / normalized data used during matching and analysis
`data/processed/`	Validated matched samples and analytical extracts
`notebooks/`	Exploratory audits and feasibility work; keep them numbered and focused
`src/forecastcheck/clients/`	Small API / data-source clients after prototypes work
`src/forecastcheck/ingestion/`	Reusable retrieval and loading operations
`src/forecastcheck/validation/`	Schema, range, missingness, duplicate, and provenance checks
`src/forecastcheck/matching/`	Time normalization and forecast-observation matching logic
`src/forecastcheck/analytics/`	Forecast metrics and analysis functions
`scripts/`	Runnable command-line entry points for repeated tasks
`tests/`	Automated tests for transformations, matching, and metrics
`reports/`	Human-readable audit and analysis results, tables, and charts
`logs/`	Local logs; normally do not commit operational logs
`.github/workflows/`	CI workflows later; scheduled ingestion is deferred until persistent storage is selected
What not to build yet
Do not create all production database tables, a full ETL package, a Streamlit app, a Power BI model, cloud deployment, or complex orchestration at this stage. The source audit may change the model, station list, variables, or ingestion method.
3.3 Environment recommendation
Use a project-isolated environment rather than mixing this project's packages into unrelated environments.
Python: use Python 3.11.x (the user's existing Python 3.11.14 setup is suitable).
Editor: VS Code.
Version control: Git and GitHub.
Initial packages should stay lean: `pandas`, `requests` or `httpx` (choose one), `pyarrow`, `meteostat`, `PyYAML`, `python-dotenv`, `jupyter`, `matplotlib`, and `pytest`.
Add PostgreSQL drivers / SQLAlchemy, Power BI-related packages, Docker, and deployment components only when their stages begin.
Do not install every possible dependency at the start. Record exact versions in `pyproject.toml` once the environment is working.
Environment deliverable
[ ] Virtual environment created and activated.
[ ] VS Code is using the correct interpreter.
[ ] Notebook kernel uses the same environment.
[ ] `00_environment_smoke_test.ipynb` can import the initial packages.
[ ] A tiny test request can be made to each source without exposing credentials.
[ ] `.gitignore` excludes `.venv/`, environment files, Python cache, notebook checkpoints, logs, and large local data.
3.4 Data handling rules
Do not commit large raw Parquet / CSV / JSON datasets to GitHub.
Keep raw downloaded data locally and make the pipeline able to re-fetch or document how to obtain it.
Commit small schemas, metadata, reports, and sample fixtures only when licensing allows.
Do not commit secrets, tokens, passwords, or `.env` files.
Put placeholders in `.env.example`; do not place actual secrets there.
Include a `data/README.md` explaining what is downloaded, where it comes from, and why raw data is not committed.
Keep raw responses immutable where practical; write cleaned outputs to interim / processed locations.
---
4. Stage 0 — Workspace and scaffold
Purpose: Prepare a clean, reproducible environment in which the feasibility audit can be performed.
Session 0.1 — Create repository and folders
Tasks:
[ ] Create the GitHub repository `forecastcheck-egypt` (or use a different name if preferred).
[ ] Clone it locally and open it in VS Code.
[ ] Create the provisional folder tree in Section 3.
[ ] Add the blueprint to the repository as `PROJECT_BLUEPRINT.md`.
[ ] Create initial `README.md`, `DATA_SOURCES.md`, and `data/README.md` placeholders.
[ ] Add a sensible `.gitignore`.
[ ] Make the initial commit.
Deliverables:
A clean repository with the provisional directory structure.
Initial commit documenting the project scaffold.
Exit criteria:
The repository clones cleanly.
No local environment, secret, or raw data is accidentally committed.
Session 0.2 — Create Python environment
Tasks:
[ ] Create and activate a project-local Python 3.11 environment.
[ ] Install only the initial feasibility packages.
[ ] Select the correct VS Code interpreter and Jupyter kernel.
[ ] Run a notebook that reports Python and package versions.
[ ] Check Git status and confirm the environment is ignored.
Deliverables:
`notebooks/00_environment_smoke_test.ipynb`.
Initial dependency declaration in `pyproject.toml`.
Exit criteria:
Notebook executes from top to bottom in the project environment.
---
5. Stage 1 — Data-source validation
Purpose: Prove that the proposed forecast and observation sources can provide the fields, historical coverage, timestamps, and provenance required by the project.
Do not move to a broad historical download until this stage is complete.
5.1 Questions the audit must answer
Open-Meteo
[ ] Does the Single Runs API return the chosen model for Cairo coordinates?
[ ] Which exact model identifiers does the endpoint accept for ECMWF IFS HRES and GFS Global?
[ ] Which initialization cycles are available for each model?
[ ] What is the earliest retrievable run for each model?
[ ] Are the same variables available for both models?
[ ] Does the API return hourly `temperature_2m` values for the selected run?
[ ] What time zone is returned when `timezone=UTC` is explicitly requested?
[ ] Does the response expose returned grid coordinates / elevation? Record them if present.
[ ] What are the response structure, units, error behaviours, and rate limits?
[ ] Are there missing runs or missing forecast hours?
[ ] Does the API provide stable, repeatable output for the same model, run, location, and parameters?
Meteostat
[ ] Does Cairo station `62366` exist in the current station directory?
[ ] Does the current station inventory show hourly data for the proposed period?
[ ] Can hourly temperature observations be fetched for a sample date range?
[ ] Can model-filled values be excluded using `model=False` in the installed Python library?
[ ] If using bulk hourly data, can source columns identify the provenance of each temperature value?
[ ] What percentage of hours have usable observed temperature values?
[ ] Are there duplicate timestamps, missing periods, suspicious values, or provider changes?
[ ] Is the timestamp UTC, and how is the station's `Africa/Cairo` time zone represented?
[ ] Are the records delayed? Meteostat documentation says recent bulk hourly data may take up to 24 hours to appear.
Licensing and operational constraints
[ ] Record Open-Meteo's free-tier limits and non-commercial restrictions.
[ ] Record attribution requirements for Open-Meteo and Meteostat.
[ ] Check whether the intended public portfolio / LinkedIn promotion requires clarification or paid API access under Open-Meteo's terms.
[ ] Record whether raw data may be redistributed and what should remain outside GitHub.
[ ] Record expected API update cadence and reasonable polling frequency.
Session 1.1 — Open-Meteo API probe
Tasks:
[ ] Read the current Previous Runs and Single Runs API documentation.
[ ] Test one known Cairo coordinate and one known initialization time.
[ ] Probe ECMWF IFS HRES 9 km.
[ ] Probe NCEP GFS Global.
[ ] Request only hourly 2-metre temperature initially.
[ ] Request UTC timestamps and metric units explicitly.
[ ] Save the raw JSON response locally, unmodified.
[ ] Record model identifier, run, request parameters, response timestamp, grid metadata, output timestamps, and units.
[ ] Test one unavailable / invalid run to understand error handling.
Deliverables:
`notebooks/01_open_meteo_source_audit.ipynb`.
One or more small raw JSON probe files under `data/raw/open_meteo/`.
`reports/data_source_audit/open_meteo_audit.md`.
Exit criteria:
At least one successful historical Single Runs response is saved for each candidate model, or a clearly documented reason why a model cannot be used.
Exact model identifiers and run cycle behaviour are recorded rather than guessed.
Session 1.2 — Meteostat station probe
Tasks:
[ ] Re-check Cairo station metadata and inventory.
[ ] Fetch a small sample of hourly observations for Cairo.
[ ] Use `model=False` when using the Meteostat Python `hourly()` interface.
[ ] Confirm the setting really excludes model data in the installed library version.
[ ] Inspect temperature, timestamp, missing values, duplicates, and source metadata.
[ ] Confirm UTC timestamp handling and station time-zone metadata.
[ ] Repeat a small check for Luxor and Hurghada, but do not commit to using them yet.
[ ] Record any data gaps and source-provider changes.
Deliverables:
`notebooks/02_meteostat_station_audit.ipynb`.
Small raw / audit extracts under `data/raw/meteostat/` if licensing and size permit.
`reports/data_source_audit/meteostat_audit.md`.
A candidate station inventory table.
Exit criteria:
Cairo has a usable hourly observational series for a defined sample period, with model-derived values excluded or clearly identified.
The station's timestamp convention is understood.
Session 1.3 — Source comparison and go / no-go decision
Tasks:
[ ] Compare the forecast and observation coverage periods.
[ ] Identify the common model archive period.
[ ] Confirm temperature units and timestamps.
[ ] Check station observation completeness.
[ ] Identify what the returned model grid represents relative to the station.
[ ] Review licensing and attribution constraints.
[ ] Write remaining risks and unresolved issues.
Deliverables:
`reports/data_source_audit/data_source_audit.md` (combined report).
`DATA_SOURCES.md` populated with source, endpoint, data, access, license, attribution, update cadence, and limitations.
A short go / no-go decision: proceed, narrow, or replace a source.
Exit criteria:
The team can explain where forecast and observed values come from and how reliable each source is.
No model-filled station value is being treated as ground truth.
The source combination has a viable overlapping period.
---
6. Stage 2 — Forecast-observation matching
Purpose: Build a trustworthy matched dataset where each forecast is paired with an observation of the same variable, location, and valid time.
This is the most important feasibility stage. If matching is not reliable, the accuracy analysis is not valid.
6.1 Initial matching design
Start with:
Location: Cairo International Airport station (`62366`).
Variable: 2-metre air temperature.
Models: ECMWF IFS HRES 9 km and NCEP GFS Global, only if both pass Stage 1.
Run cycle: start with one fixed daily cycle, provisionally `00:00 UTC`, after confirming availability for both models. Do not mix run cycles in the first prototype.
Lead times: 24, 48, and 72 hours from the model initialization time.
Period: select a sample inside the common availability window found in Stage 1. For a multi-model Single Runs comparison, the likely common starting point is 2 April 2026, but the audit must confirm it.
A fixed 00 UTC run makes the first comparison easier to explain and avoids mixing multiple model cycles. Once the pipeline works, additional cycles can be added as a separate analysis dimension.
6.2 Matching rules
Store all timestamps internally in UTC.
Request Open-Meteo data with `timezone=UTC`.
Use Meteostat station records in UTC; its Python interface defaults to UTC when no time zone is specified.
Preserve the model initialization timestamp separately from the forecast valid timestamp.
Compute `valid_time_utc = run_init_time_utc + lead_hours` for the selected forecast lead.
Match forecast and observation using the same station / location mapping and exact valid timestamp for the first MVP.
Do not silently round, interpolate, or fill missing observations to create matches.
If timestamps do not align, report the mismatch and investigate the source convention. Do not hide it with a merge workaround.
Record the model grid coordinate / elevation and the station coordinate / elevation to document spatial representativeness.
Preserve unmatched forecast and observation records so that match coverage can be measured.
If Meteostat's hourly observation timestamp and forecast valid timestamp use different aggregation conventions, document that explicitly and determine whether an exact-hour comparison is defensible. Do not assume that timestamps with the same printed hour always represent the same measurement interval.
6.3 Proposed matched-record fields
Each matched row should contain at least:
Field	Meaning
`location_id`	Project location identifier, e.g. `CAI`
`station_id`	Meteostat station ID, e.g. `62366`
`model_id`	Stable internal model identifier
`model_name`	Human-readable model name
`run_init_time_utc`	Forecast model initialization time
`valid_time_utc`	Time for which the forecast is valid
`lead_hours`	Hours between model initialization and valid time
`forecast_temp_c`	Forecast 2-metre temperature in °C
`observed_temp_c`	Station-observed temperature in °C
`forecast_grid_lat`	Returned forecast grid latitude, if available
`forecast_grid_lon`	Returned forecast grid longitude, if available
`forecast_grid_elevation_m`	Returned grid elevation, if available
`station_lat` / `station_lon`	Station coordinates
`station_elevation_m`	Station elevation
`observation_source`	Source / provider provenance if available
`observation_is_model_filled`	Must be false for verification records
`forecast_retrieved_at_utc`	Retrieval timestamp
`observation_retrieved_at_utc`	Retrieval timestamp
Also retain the raw-source file reference or checksum outside the matched table.
Session 2.1 — Build a tiny manual match
Tasks:
[ ] Select a small sample of model runs and a short sample period.
[ ] Retrieve an individual run for each candidate model.
[ ] Retrieve the corresponding Cairo observations.
[ ] Normalize both time series to UTC.
[ ] Extract the 24-, 48-, and 72-hour forecast values from each run.
[ ] Join each forecast to the observation at the same valid time.
[ ] Inspect several matched and unmatched rows manually.
Deliverables:
`notebooks/03_forecast_observation_matching.ipynb` (prototype section).
`data/interim/cairo_matching_sample.parquet` or CSV.
`reports/matching/manual_matching_check.md`.
Exit criteria:
The user can trace a matched record back to its model, initialization time, forecast valid time, station, and raw data.
Session 2.2 — Coverage and data-quality report
Tasks:
[ ] Count requested forecast records.
[ ] Count successful forecast records.
[ ] Count eligible station-observation records.
[ ] Count matched records.
[ ] Calculate match coverage by model and lead time.
[ ] Count duplicate keys and unmatched records.
[ ] Check missing / implausible temperatures and time-zone errors.
[ ] Verify that all matched observation values are true observations, not model-filled values.
Deliverables:
`reports/matching/matching_quality_report.md`.
Coverage table by model and lead time.
A validated matched sample saved in `data/processed/`.
Exit criteria:
Match coverage is quantified, not assumed.
All excluded records have documented reasons.
The matching logic can be rerun and produces the same result for the same input files.
Session 2.3 — Reproducibility and matching tests
Tasks:
[ ] Move stable matching logic from the notebook into `src/forecastcheck/matching/`.
[ ] Add tests for UTC normalization, lead-time calculation, exact matching, duplicate detection, and missing records.
[ ] Test a deliberately incorrect timestamp and confirm the test / validation catches it.
[ ] Document the matching rules.
Deliverables:
Reusable matching module.
Automated tests under `tests/`.
`docs/matching_methodology.md`.
Exit criteria:
Matching is no longer only a notebook sequence; it can be run and tested consistently.
---
7. Stage 3 — Initial analytical results
Purpose: Establish whether the project can produce meaningful and defensible insights before investing in the full application.
7.1 Core metrics
Let `forecast` be the predicted temperature and `observation` be the matched station temperature. Define error consistently as:
`error = forecast - observation`
Metric	Definition	Interpretation
MAE	Mean of `abs(forecast - observation)`	Average absolute error, in °C
RMSE	Square root of mean squared error	Penalizes larger errors more strongly, in °C
MBE / Mean Bias Error	Mean of `forecast - observation`	Positive means overforecast; negative means underforecast
Median Absolute Error	Median of absolute error	Typical error, less affected by extreme values
P90 Absolute Error	90th percentile of absolute error	A view of larger but not most extreme errors
`n`	Number of matched forecast-observation pairs	Always show sample size alongside metrics
Do not report a metric without its sample size and evaluation period.
7.2 Required comparisons
Model A vs Model B on the same station, variable, dates, lead times, and matched valid times.
24h vs 48h vs 72h lead time for each model.
Error distribution, not only average error.
Overforecasting vs underforecasting (bias).
Hour-of-day analysis, if sample size supports it.
Monthly / seasonal comparison only when the evaluation period and sample sizes support it.
Fair-comparison rule: compare models on the same common matched records whenever possible. If their usable samples differ, report the difference and do not present the results as a perfectly controlled head-to-head comparison.
7.3 Baseline comparison
A model leaderboard is more informative if it includes a simple baseline. Do not select a baseline casually.
Candidates include:
A persistence-style baseline (e.g. using the most recent available observation at forecast issue time).
A same-hour-previous-day baseline.
A seasonal/hour-of-day climatology baseline, if sufficient historical station observations are available.
Choose a baseline only after checking that the necessary information would have been available at the forecast issue time. Avoid data leakage. For an initial result, it is acceptable to report model-to-model metrics first and mark the baseline as a later improvement.
7.4 Statistical discipline
Inspect distributions and outliers before interpreting results.
Do not assume forecast errors are normally distributed.
If comparing model errors inferentially, use paired comparisons on common valid times. A paired bootstrap / block bootstrap may be more defensible than treating every hourly observation as independent.
Account for serial correlation in time-series observations.
If creating a bias-correction model, use chronological training / validation / test partitions. Never randomly split future and past observations in a way that leaks information.
Do not claim that a difference is meaningful solely because one sample MAE is numerically smaller.
Do not claim that forecasts are “accurate” or “inaccurate” without defining the benchmark and evaluation period.
Session 3.1 — First metrics
Tasks:
[ ] Calculate MAE, RMSE, MBE, median absolute error, P90 absolute error, and sample size.
[ ] Calculate metrics for each model and lead time.
[ ] Use a shared matched sample for head-to-head comparisons.
[ ] Inspect absolute-error and signed-error distributions.
Deliverables:
`notebooks/04_initial_forecast_analysis.ipynb`.
`reports/initial_analysis/model_metrics.csv`.
`reports/initial_analysis/initial_results.md`.
Session 3.2 — First analytical story
Tasks:
[ ] Identify the clearest result supported by the data.
[ ] Identify one counterintuitive result, if one exists.
[ ] Identify one limitation that materially affects the result.
[ ] Create three or four clean analytical charts.
[ ] Write a short explanation in plain language.
Deliverables:
A small set of charts in `reports/figures/`.
A one-page initial findings report.
A preliminary “what we can and cannot conclude” section.
Exit criteria:
There is at least one defensible analytical finding, not just a set of charts.
Limitations and sample sizes are visible.
If the data is insufficient, that is documented and the project scope is narrowed before implementation.
---
8. Stage 4 — Final project specification and scope freeze
Purpose: Convert the evidence gathered in Stages 1–3 into the final implementation requirements.
This is where the provisional scaffold becomes a production project structure.
Decisions to finalize
Data scope
[ ] Confirm which models pass the API audit.
[ ] Confirm the common historical evaluation window.
[ ] Confirm which station(s) pass observation-quality checks.
[ ] Confirm whether the MVP uses only temperature.
[ ] Confirm the initial lead times (24h, 48h, 72h).
[ ] Decide whether one daily run or multiple daily model cycles are included.
[ ] Confirm API terms and attribution plan for public use.
Product scope
[ ] Decide whether the MVP includes only the Forecast Accuracy Lab or also a basic current/upcoming forecast view.
[ ] Define supported locations.
[ ] Define dashboard filters.
[ ] Define metrics and charts.
[ ] Define the refresh cadence, based on actual source availability.
Engineering scope
[ ] Confirm database technology and schema.
[ ] Define raw, staging, and analytical data layers.
[ ] Define idempotency / duplicate handling.
[ ] Define logging and error handling.
[ ] Define data-quality checks and failure behaviour.
[ ] Define test coverage.
[ ] Decide how scheduled jobs will persist data.
Deployment decision
GitHub Actions runners are ephemeral. They are suitable for CI tests, but a PostgreSQL database started inside a scheduled GitHub Actions job will not persist after the runner disappears. Do not claim a continuously updating production pipeline until a durable storage / database location and its cost / free-tier limits are chosen.
Possible later options:
A local machine that runs scheduled ingestion while the project is being developed.
A managed PostgreSQL service with a persistent database.
Object storage for immutable Parquet extracts plus a database for analytical serving.
A small hosted service only after access terms and storage requirements are clear.
Do not select a hosted provider purely because it has a free tier; confirm current quotas, sleep behaviour, persistence, network access, and billing terms at implementation time.
Multi-city amendment (decided 2026-12-18)
The MVP supports multiple Egyptian cities through a shared, configuration-driven pipeline (configs/cities.yaml). Cairo (Meteostat 62366, HECA) stays the frozen Stage 3 benchmark. Candidate stations, not yet approved: Alexandria / Nouzha (62318, HEAX), Luxor (62405, HELX), Hurghada (62463, HEGN).
A candidate is included only after passing the same station-validation gates as Cairo (metadata and coordinates, actual hourly availability with model=False, observation source classes, completeness, value plausibility, timestamp and convention check against the IEM archive, station-to-grid distance, common evaluation period). Inventory date ranges are not evidence of coverage. Thresholds are fixed before looking at candidate data. See docs/project_specification.md section 6.
Location-level MAE, RMSE and bias stay primary. No overall metric is shown without a documented weighting (docs/decisions/ADR-0004). The dashboard has a single-select location selector and a city comparison page.
Unchanged: models, temperature only, forecast horizons, 00 UTC initialization, manual refresh, PostgreSQL, Power BI Desktop.
Station validation runs as Stage 4 work before the scope freeze. Stage 5 does not start until it is complete.
Final specification deliverables
`docs/project_specification.md` — approved requirements and MVP acceptance criteria.
`docs/data_dictionary.md` — fields, types, units, definitions, and provenance.
`docs/matching_methodology.md` — final matching and evaluation design.
`docs/architecture.md` — approved architecture diagram and component responsibilities.
`docs/decisions/` — short ADRs recording major decisions and why alternatives were rejected.
Updated `README.md` with the final problem statement and verified sources.
Exit criteria:
Scope is small enough to finish and demonstrate.
Every feature has a reason and an acceptance criterion.
No technology is included only to decorate the CV.
---
9. Proposed final implementation architecture
This architecture is provisional until Stage 4.
```text
Open-Meteo Single Runs / Forecast API         Meteostat hourly station observations
                  |                                            |
                  v                                            v
         Forecast source client                       Observation source client
                  |                                            |
                  +----------------------+---------------------+
                                         |
                                         v
                                Raw source storage
                         (immutable JSON / CSV / Parquet)
                                         |
                                         v
                              Validation and normalization
                     (schema, units, timestamps, source, ranges)
                                         |
                                         v
                                PostgreSQL storage
                     (runs, models, stations, forecasts, observations)
                                         |
                    +--------------------+--------------------+
                    |                                         |
                    v                                         v
            Forecast matching                         Current forecast view
                    |
                    v
          Verification / metric layer
                    |
                    v
            SQL analytical views
                    |
                    v
               Power BI report
```
9.1 Proposed database entities
Do not create these tables before Stage 4 confirms the requirements. They are a design candidate.
Entity / table	Purpose
`dim_location`	Project city / location, requested coordinates, and status (benchmark / candidate / validated / rejected)
`dim_station`	Observation station metadata and station identifiers
`dim_weather_model`	Provider, model name, model identifier, resolution, and metadata
`forecast_run`	One model initialization/run, run timestamp, source, retrieval metadata
`fact_forecast_hourly`	Forecast values by run, valid time, location, variable, and lead time
`fact_observation_hourly`	Observation values by station, valid time, variable, and provenance
`fact_forecast_verification`	Matched forecast and observation with error fields
`etl_run_log`	Ingestion run status, row counts, errors, and duration
`location_station`	Which station represents which location, and for what period
`observation_review`	Evidence-backed exclusions and reviewed-and-kept observation hours
`station_validation_result`	Pass / fail result of every station-validation gate per location
Important grain / key rules
A forecast is identified by model + run initialization + location/grid + valid time + variable (and units where needed). In the MVP the variable is temperature only, and the location is part of the run key.
An observation is identified by station + valid time + variable + source/provenance when the source can report duplicate records.
A verification row references exactly one forecast record and one eligible observation record.
Keep raw payloads separately; database rows should be traceable to their raw source response.
Use unique constraints / upserts to make ingestion rerunnable without duplicating data.
Do not update old forecast predictions to the newest forecast value; preserve each run as its own record.
9.2 Pipeline layers
Raw: source responses preserved as received, with request metadata and retrieval timestamp.
Staging / normalized: consistent column names, units, UTC timestamps, validated types, and source provenance.
Analytical: matched forecast-observation records and precomputed metrics / views.
This is a lightweight layered design. It is enough to demonstrate data-engineering discipline without building an unnecessarily large platform.
---
10. Stage 5 — Build the reusable ingestion and data-quality pipeline
Start only after Stage 4 scope freeze.
Session 5.1 — Source clients
[ ] Move successful API probes into reusable source-client modules.
[ ] Separate request construction, HTTP execution, parsing, and validation.
[ ] Add timeouts and bounded retries for transient failures.
[ ] Handle non-success HTTP status codes and malformed responses.
[ ] Log source, model, location, run, retrieval time, and response status.
[ ] Cache responses and avoid repeated unnecessary requests.
Deliverables:
Reusable Open-Meteo client.
Reusable Meteostat observation loader.
Unit tests for parsing and error cases.
Session 5.2 — Raw and normalized data
[ ] Save immutable raw responses.
[ ] Normalize schema and units.
[ ] Standardize UTC timestamps.
[ ] Preserve model and station provenance.
[ ] Write normalized Parquet extracts.
[ ] Produce a data dictionary.
Deliverables:
Reusable ingestion / normalization modules.
Normalized sample datasets.
Data-quality report.
Session 5.3 — Data validation
Minimum checks:
Required columns exist.
Types are correct.
Forecast timestamps are increasing and valid.
Run timestamp and lead time are consistent.
Temperature values are within an intentionally broad plausibility range; flag rather than silently delete unusual records.
Units are consistent (°C for the MVP).
Station / model identifiers are recognized.
Duplicate business keys are detected.
Missing data is counted and reported.
Model-filled observation values are excluded from verification.
Raw record counts and normalized record counts reconcile.
Deliverables:
Automated validation module.
Tests for expected failures and edge cases.
Validation report with pass / warning / fail status.
Session 5.4 — Automated repeatability
[ ] Make ingestion safe to rerun.
[ ] Implement idempotent inserts / upserts where applicable.
[ ] Record each pipeline execution in an ingestion log.
[ ] Ensure failures are visible and do not silently produce incomplete success outputs.
Deliverable:
A documented end-to-end local pipeline command.
---
11. Stage 6 — PostgreSQL and SQL analytics
This stage makes the project directly relevant to the SQL skills being developed for analyst internships.
Database work
[ ] Design and document the final schema.
[ ] Create tables and constraints.
[ ] Add appropriate primary keys and foreign keys.
[ ] Create indexes for common filters (model, station, run time, valid time, lead time).
[ ] Load normalized forecast and observation data.
[ ] Load / generate matched verification records.
[ ] Test reruns and duplicate prevention.
SQL analysis examples
MAE / RMSE / MBE by model and lead time.
Model ranking by location over a common period.
Monthly error trends.
Error by hour of day.
Largest forecast misses.
Days / periods with systematic overforecasting or underforecasting.
Observation coverage and matched-record counts.
Model comparisons restricted to shared valid timestamps.
Deliverables:
SQL schema / migrations.
Documented analytical SQL queries or views.
Example query outputs.
Tests for key metric logic (where practical).
---
12. Stage 7 — Statistical analysis and optional bias correction
First analytical release
[ ] Reproduce metrics from the Stage 3 pilot using the database-backed pipeline.
[ ] Compare models fairly on common matched samples.
[ ] Examine error distributions and outliers.
[ ] Break down results by forecast lead time.
[ ] Break down results by station / location once enough locations pass audit.
[ ] Examine monthly / seasonal patterns only where sample sizes justify it.
[ ] Document uncertainty and data limitations.
Optional statistical extension
Investigate whether systematic forecast bias can be corrected locally.
Possible sequence:
Diagnose whether a stable bias exists.
Create a simple correction method (e.g. conditional mean bias by season / lead / hour) using training data only.
Evaluate the corrected forecast on a later chronological holdout period.
Compare uncorrected and corrected MAE / RMSE / bias.
Confirm that any apparent improvement is not caused by leakage or overfitting.
Do not add machine learning unless a simpler statistical correction is insufficient and a more complex method is justified.
Deliverables:
Reproducible analysis notebook or script.
Final model-performance tables.
Statistical methodology note.
A short findings report with limitations.
---
13. Stage 8 — Power BI and final demonstration
Proposed dashboard pages
Page 1 — Egypt Weather Overview
Purpose: answer the basic public question, “What is the weather forecast for this location?”
Potential elements:
Location selector.
Current / upcoming forecast summary.
Hourly temperature trend.
Daily maximum / minimum temperature if data is appropriate.
Wind, humidity, and precipitation only after those variables are validated.
Last updated timestamp and source attribution.
This page is secondary to the analytical project. Do not let it consume the project before forecast verification works.
Page 2 — Forecast Accuracy Lab
Purpose: compare the models.
Potential elements:
Model selector.
Location selector.
Lead-time selector.
MAE / RMSE / bias cards, each accompanied by sample count and evaluation period.
Model comparison chart.
Error distribution.
Actual versus forecast time series.
Signed error / bias trend.
Page 3 — Model Performance & Insights
Purpose: explain what the data reveals.
Potential elements:
Monthly or seasonal performance.
Forecast error by hour of day.
Largest misses and their context.
Systematic over / underestimation.
A short text panel explaining the main findings and caveats.
Three pages are a target, not a requirement. Two excellent pages are better than three weak pages.
Dashboard acceptance criteria
[ ] Every displayed metric can be traced to a defined calculation.
[ ] The dashboard shows the evaluation period and sample size.
[ ] Filters work consistently.
[ ] Units are visible.
[ ] Data refresh / last-updated timestamp is visible.
[ ] No synthetic / illustrative values are presented as real results.
[ ] The dashboard explains that station observations are a reference, not perfect city-wide truth.
[ ] Attribution and disclaimer are visible.
---
14. Stage 9 — Reliability, automation, and deployment
Reliability features
[ ] Structured logging.
[ ] Retries for temporary network problems.
[ ] Timeouts and clear API error handling.
[ ] Data validation before database loading.
[ ] Idempotent loading.
[ ] Record counts and pipeline-run status.
[ ] Tests for parsing, matching, and metrics.
[ ] CI workflow running tests on pushes / pull requests.
Scheduled ingestion
The sources have different publication rhythms:
Open-Meteo global model runs update multiple times per day; run availability follows model computation and publication delays.
Meteostat bulk hourly data is updated regularly, with recent hourly data potentially available only after up to 24 hours.
A sensible future design is to ingest newly available forecast runs after they are published, then reconcile observations after their expected delay. The exact cadence should be chosen from the source audit, not guessed.
Do not run a scheduled workflow that writes to a disposable GitHub Actions filesystem and assume the database will persist. CI can run on GitHub Actions. Persistent scheduled ingestion needs a durable database / storage destination.
Deployment order
Make the pipeline work locally.
Make it repeatable and tested.
Decide persistent storage and operational cost.
Automate ingestion.
Publish a dashboard / app if the data-source terms permit it.
A public app is optional. A polished GitHub repository, documented analysis, Power BI report, screenshots, and a short demonstration can already make a strong portfolio deliverable.
---
15. Stage 10 — Portfolio packaging and LinkedIn presentation
The goal is not only to finish the technical work. It is to make the project easy to understand and discuss.
GitHub README should contain
One-sentence project summary.
The question the project investigates.
Why the question matters in Egypt.
Architecture diagram.
Data-source table and attribution.
Explanation of forecast runs vs observations.
Methodology and metric definitions.
Main findings (only actual verified results).
Dashboard screenshots / link.
How to reproduce the project.
Known limitations.
Future improvements.
Portfolio deliverables
Public GitHub repository with clean structure.
Architecture diagram.
Data-source audit and methodology documents.
Reproducible pipeline.
SQL analysis.
Power BI dashboard.
A short project demonstration (roughly 60–120 seconds is sufficient).
LinkedIn post with the problem, what was built, the most interesting verified finding, and the technical lessons.
CV bullet template — fill in only after the work is complete
> Built **ForecastCheck Egypt**, an API-driven weather forecast verification and analytics pipeline using Python, PostgreSQL, SQL, and Power BI. Collected archived model runs and station observations, implemented data-quality and forecast-matching checks, and evaluated model performance using MAE, RMSE, and bias across [verified locations], [verified period], and [verified lead times].
Do not insert record counts, performance improvements, or model rankings until they have been measured and can be reproduced.
---
16. AI-assisted development rules
The project may be developed with AI coding assistants. This is acceptable, but the repository must remain understandable and testable.
For every coding task, ask the agent to:
Inspect the existing repository and relevant files before editing.
Work on one defined task / deliverable at a time.
Explain the proposed change before making broad structural edits.
Avoid inventing API responses, data fields, station coverage, or analytical results.
Use the official source documentation and existing audit evidence.
Add tests for important transformations and edge cases.
Preserve raw data and provenance.
Avoid adding dependencies unless they solve a stated requirement.
Report files changed, commands run, test results, and remaining limitations.
Never mark a stage complete just because the code was generated.
What the project owner must be able to explain
Why these models and stations were selected.
What the forecast initialization time and valid time mean.
How lead time is calculated.
How a forecast is matched to a station observation.
Why model-filled observations are excluded.
What MAE, RMSE, and bias mean.
How the model comparison is kept fair.
What the database tables represent.
How ingestion avoids duplicate rows.
What happens if an API request fails or returns incomplete data.
What the dashboard can and cannot conclude.
The goal is to become capable of directing, reviewing, testing, and defending AI-assisted engineering work — not to pretend every line was handwritten.
---
17. Risk register and safeguards
Risk	Why it matters	Safeguard
Meteostat model-filled values enter the observation series	Could invalidate forecast verification	Use `model=False` where supported; inspect `_source` fields; verify provenance
Station coverage is sparse	Small or biased sample	Quantify coverage; begin with one station; narrow analysis if needed
Forecast model archive is incomplete	Comparison periods may differ	Use common overlap; record missing runs; never silently compare different date ranges
Wrong model identifier / run cycle	API may return wrong or unavailable output	Probe exact models and cycles; save raw responses and parameters
UTC / local-time mismatch	Forecasts matched to the wrong observation hour	Store UTC internally; test daylight-saving and timezone conversion explicitly
Grid cell differs from station environment	Forecast error includes spatial representativeness difference	Store station and grid coordinates / elevation; describe limitation
Model version changes over time	Long-term model comparison may mix configurations	Record model metadata / update dates; split analysis around major model changes where needed
Meteostat data is delayed / revised	Latest days may be incomplete	Use delayed reconciliation; record retrieval time; allow backfills
API availability / terms change	Pipeline can stop or public app may breach terms	Document terms; cache; use source abstraction; re-check before deployment
Public GitHub Actions storage is ephemeral	Scheduled pipeline data may disappear	Separate CI from ingestion; choose durable storage before scheduling
Overclaiming forecast skill	Results may be misrepresented	Show sample count, period, metrics, and caveats; avoid causal claims
Overengineering	Project becomes too large to finish	Keep MVP to Cairo, two models, temperature, and three lead times
---
18. Master progress checklist
Stage 0 — Workspace
[x] Repository created.
[x] Provisional folder scaffold created.
[x] Python 3.11 environment configured (3.13.11 used instead).
[x] VS Code and Jupyter use correct environment.
[x] Initial dependencies installed.
[x] Git ignore / raw data rules checked.
Stage 1 — Data-source validation
[x] Open-Meteo Single Runs tested for ECMWF candidate.
[x] Open-Meteo Single Runs tested for GFS candidate.
[x] Exact model identifiers and run cycles recorded.
[x] Earliest available run / common overlap identified.
[ ] Meteostat Cairo station metadata verified.
[x] Meteostat `model=False` behaviour verified.
[x] Observation provenance and missingness audited.
[x] License / attribution / deployment restrictions recorded.
[x] Combined source audit report completed.
[x] Go / no-go decision recorded.
Stage 2 — Forecast-observation matching
[x] Sample forecast runs acquired.
[x] Sample observations acquired.
[x] UTC normalization verified.
[x] Forecast lead time calculated correctly.
[x] Exact valid-time matches inspected manually.
[x] Unmatched and duplicate records reported.
[x] Match-coverage report completed.
[x] Matching code extracted and tested.
Stage 3 — Initial analysis
[x] MAE calculated.
[x] RMSE calculated.
[x] Mean bias calculated.
[x] Median / P90 absolute error calculated.
[x] Model comparison made on common matched records.
[x] Error distributions inspected.
[x] Initial charts produced.
[x] Initial findings and limitations documented.
Stage 4 — Final specification
[ ] Models, stations, dates, and variables frozen.
[ ] MVP product features frozen.
[ ] Database schema approved.
[ ] Architecture diagram approved.
[ ] Refresh / storage design approved.
[ ] Public deployment / license decision made.
[ ] Final project specification written.
[ ] Cairo Stage 3 benchmark tagged and declared frozen.
[ ] Multi-city location registry designed (configs/cities.yaml).
[ ] Station-validation gates and thresholds fixed (before candidate data is examined).
[ ] Station validation completed for Cairo (control) and the three candidates.
[ ] Validated locations approved by the project owner; rejected locations documented.
[ ] Aggregation and weighting method documented.
[ ] Dashboard location selector and city comparison page specified.
Stages 5–10 — Implementation and presentation
[ ] Reusable ingestion clients built.
[ ] Validation and logging implemented.
[ ] Database schema and loaders built.
[ ] SQL analytical views / queries built.
[ ] Statistical analysis reproduced from database.
[ ] Power BI dashboard built.
[ ] Tests and CI implemented.
[ ] Persistent storage / scheduled ingestion implemented if justified.
[ ] README and source attribution completed.
[ ] Demonstration video / screenshots prepared.
[ ] CV bullet and LinkedIn post prepared using verified results.
---
19. Source references
The following official documentation and station records were checked during preparation on 16 December 2026. Re-check them during the source audit because APIs, inventories, model identifiers, terms, and data availability can change.
Open-Meteo
Previous Runs API — fixed lead-time offsets, model archive notes, and API behaviour.
Single Runs API — individual run retrieval, model initialization time, archive coverage, and forecast variables.
Historical Forecast API — distinction between stitched historical forecast series and individual runs.
Forecast API — current forecast parameters and available variables.
Terms of Use — non-commercial access, rate limits, and CC BY 4.0 conditions.
Meteostat
Meteostat documentation — data interfaces and data characteristics.
Python hourly API — `model`, `providers`, `timezone`, and hourly station data.
Hourly station data — bulk station/year files and per-field source columns.
Bulk data — Parquet data, access, update cycle, and format notes.
Real-time observations — raw observation feed and its limitations.
Weather station directory — station metadata and inventories.
Meteostat license — CC BY 4.0 and attribution.
Cairo International Airport — station 62366.
Luxor — station 62405.
Hurghada — station 62463.
---
20. Immediate next action
Start with Stage 0, Session 0.1: create the provisional repository scaffold.
Then configure the Python environment and move directly into the Open-Meteo and Meteostat source audits. Do not build the full application yet.
The first meaningful success is not a dashboard. It is a small, reproducible Cairo sample in which an archived forecast from a named model and a genuine station observation are matched at the same UTC valid time, with the source and provenance of both values known.
Once that works, the project has a sound foundation.