-- One row per model run and valid hour (leads 1-72), as written by
-- python -m forecastcheck.pipeline.build. Safe to run repeatedly.
CREATE TABLE IF NOT EXISTS forecast_verification (
    station_id                    text             NOT NULL,
    model_id                      text             NOT NULL,
    run_init_time_utc             timestamptz      NOT NULL,
    valid_time_utc                timestamptz      NOT NULL,
    lead_hours                    smallint         NOT NULL,
    horizon                       text             NOT NULL,
    forecast_temp_c               double precision,           -- NULL: provider returned no value
    observed_temp_c               double precision,           -- NULL: no observation (never 0)
    error_c                       double precision,           -- forecast - observed; >0 = overprediction
    observation_source            text,
    observation_provider          text,
    observation_model_filled      boolean,
    observation_raw_file          text,
    observation_retrieved_at_utc  timestamptz,
    grid_lat                      double precision NOT NULL,
    grid_lon                      double precision NOT NULL,
    grid_elevation_m              double precision NOT NULL,
    forecast_raw_file             text             NOT NULL,
    forecast_retrieved_at_utc     timestamptz,
    observation_excluded          boolean          NOT NULL,
    exclusion_reason              text,
    observation_reviewed_kept     boolean          NOT NULL,
    in_common_sample              boolean          NOT NULL,

    PRIMARY KEY (model_id, run_init_time_utc, valid_time_utc),
    CONSTRAINT fv_horizon_matches_lead CHECK (
        (horizon = '001-024h' AND lead_hours BETWEEN 1 AND 24) OR
        (horizon = '025-048h' AND lead_hours BETWEEN 25 AND 48) OR
        (horizon = '049-072h' AND lead_hours BETWEEN 49 AND 72)),
    CONSTRAINT fv_lead_is_valid_minus_run CHECK (
        lead_hours = round(extract(epoch FROM (valid_time_utc - run_init_time_utc)) / 3600)),
    CONSTRAINT fv_error_is_null_iff_input_missing CHECK (
        (error_c IS NULL) = (forecast_temp_c IS NULL OR observed_temp_c IS NULL)),
    CONSTRAINT fv_error_sign_convention CHECK (
        error_c IS NULL OR abs(error_c - (forecast_temp_c - observed_temp_c)) < 1e-9),
    CONSTRAINT fv_observation_has_source CHECK (
        observed_temp_c IS NULL OR observation_source IS NOT NULL),
    CONSTRAINT fv_no_model_filled_observations CHECK (observation_model_filled IS NOT TRUE),
    CONSTRAINT fv_common_sample_is_complete CHECK (
        NOT in_common_sample OR
        (forecast_temp_c IS NOT NULL AND observed_temp_c IS NOT NULL AND NOT observation_excluded))
);

CREATE INDEX IF NOT EXISTS fv_model_valid_idx ON forecast_verification (model_id, valid_time_utc);
CREATE INDEX IF NOT EXISTS fv_run_idx         ON forecast_verification (run_init_time_utc);
CREATE INDEX IF NOT EXISTS fv_common_sample_idx
    ON forecast_verification (model_id, horizon, valid_time_utc) WHERE in_common_sample;
