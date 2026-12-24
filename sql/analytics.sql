-- Analytical queries. error = forecast_temp_c - observed_temp_c (positive = overprediction).
-- Every query uses only common-sample rows with both values present, as in Stage 3.
-- "-- name:" lines are markers used by the tests; the queries also run as plain SQL.

-- name: metrics_by_model_horizon
WITH e AS (
    SELECT model_id, horizon, run_init_time_utc,
           forecast_temp_c - observed_temp_c AS err
    FROM forecast_verification
    WHERE in_common_sample AND forecast_temp_c IS NOT NULL AND observed_temp_c IS NOT NULL)
SELECT model_id, horizon,
       count(*)                                              AS n,
       count(DISTINCT run_init_time_utc)                     AS n_runs,
       avg(abs(err))                                         AS mae,
       sqrt(avg(err * err))                                  AS rmse,
       avg(err)                                              AS bias,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY abs(err)) AS median_ae,
       percentile_cont(0.9) WITHIN GROUP (ORDER BY abs(err)) AS p90_ae
FROM e
GROUP BY model_id, horizon
ORDER BY model_id, horizon;

-- name: monthly_mae_by_model
-- Month of the valid time in UTC, as in the Stage 3 monthly table.
SELECT to_char(valid_time_utc AT TIME ZONE 'UTC', 'YYYY-MM') AS month,
       model_id,
       count(*)                                              AS n,
       avg(abs(forecast_temp_c - observed_temp_c))           AS mae,
       avg(forecast_temp_c - observed_temp_c)                AS bias
FROM forecast_verification
WHERE in_common_sample AND forecast_temp_c IS NOT NULL AND observed_temp_c IS NOT NULL
GROUP BY 1, model_id
ORDER BY 1, model_id;

-- name: hour_of_day_by_model
-- Hour of the valid time in Africa/Cairo local time (UTC+2 or UTC+3).
SELECT extract(hour FROM valid_time_utc AT TIME ZONE 'Africa/Cairo')::int AS cairo_hour,
       model_id,
       count(*)                                              AS n,
       avg(abs(forecast_temp_c - observed_temp_c))           AS mae,
       avg(forecast_temp_c - observed_temp_c)                AS bias
FROM forecast_verification
WHERE in_common_sample AND forecast_temp_c IS NOT NULL AND observed_temp_c IS NOT NULL
GROUP BY 1, model_id
ORDER BY 1, model_id;

-- name: paired_mae_difference
-- Same run and valid hour for both models. Negative difference = ECMWF has the lower MAE.
-- The bootstrap interval stays in Python (analytics.metrics.mae_difference).
WITH e AS (
    SELECT run_init_time_utc, valid_time_utc, horizon, model_id,
           abs(forecast_temp_c - observed_temp_c) AS ae
    FROM forecast_verification
    WHERE in_common_sample AND forecast_temp_c IS NOT NULL AND observed_temp_c IS NOT NULL)
SELECT a.horizon,
       count(*)                  AS n_pairs,
       avg(a.ae)                 AS mae_ecmwf_ifs,
       avg(g.ae)                 AS mae_gfs_global,
       avg(a.ae - g.ae)          AS mae_diff_ecmwf_minus_gfs
FROM e a
JOIN e g ON g.run_init_time_utc = a.run_init_time_utc
        AND g.valid_time_utc    = a.valid_time_utc
        AND g.horizon           = a.horizon
WHERE a.model_id = 'ecmwf_ifs' AND g.model_id = 'gfs_global'
GROUP BY a.horizon
ORDER BY a.horizon;
