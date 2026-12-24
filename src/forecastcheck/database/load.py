"""Load data/processed/matched_forecast_observations.csv into PostgreSQL.

    python -m forecastcheck.database.load

Full-snapshot replacement in one transaction: the table is replaced only if every row loads
and the counts match. Any error rolls back and leaves the previous data untouched.
Connection settings come from POSTGRES_* in the environment or the repository's .env file.
"""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql

ROOT = Path(__file__).resolve().parents[3]
TABLE = "forecast_verification"
STAGE = "fv_stage"
DEFAULT_CSV = ROOT / "data/processed/matched_forecast_observations.csv"
DEFAULT_SUMMARY = ROOT / "data/processed/pipeline_summary.json"
SCHEMA_SQL = ROOT / "sql/schema.sql"

COLUMNS = [
    "station_id", "model_id", "run_init_time_utc", "valid_time_utc", "lead_hours", "horizon",
    "forecast_temp_c", "observed_temp_c", "error_c",
    "observation_source", "observation_provider", "observation_model_filled",
    "observation_raw_file", "observation_retrieved_at_utc",
    "grid_lat", "grid_lon", "grid_elevation_m", "forecast_raw_file", "forecast_retrieved_at_utc",
    "observation_excluded", "exclusion_reason", "observation_reviewed_kept", "in_common_sample"]


class LoadError(RuntimeError):
    """A load that was rejected; nothing was changed in the database."""


def connect(schema: str | None = None) -> psycopg.Connection:
    """Autocommit connection with the session time zone fixed to UTC."""
    load_dotenv(ROOT / ".env")
    conn = psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        dbname=os.environ.get("POSTGRES_DB", "forecastcheck"),
        user=os.environ.get("POSTGRES_USER", "forecastcheck"),
        password=os.environ.get("POSTGRES_PASSWORD"),
        options="-c timezone=UTC", autocommit=True, connect_timeout=5)
    if schema:
        conn.execute(sql.SQL("SET search_path TO {}, public").format(sql.Identifier(schema)))
    return conn


def apply_schema(conn: psycopg.Connection, schema_path: Path = SCHEMA_SQL) -> None:
    with conn.transaction():
        conn.execute(Path(schema_path).read_text(encoding="utf-8"))


def _csv_header_and_rows(path: Path) -> tuple[list[str], int]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            raise LoadError(f"{path.name} is empty")
        return header, sum(1 for _ in reader)


def load_snapshot(conn: psycopg.Connection, csv_path: Path = DEFAULT_CSV,
                  summary_path: Path | None = DEFAULT_SUMMARY) -> dict:
    """Replace the table contents with the CSV snapshot. Returns a result report."""
    csv_path = Path(csv_path)
    header, n_csv = _csv_header_and_rows(csv_path)
    if sorted(header) != sorted(COLUMNS):
        raise LoadError(f"CSV columns differ from the table: missing "
                        f"{sorted(set(COLUMNS) - set(header))}, unexpected "
                        f"{sorted(set(header) - set(COLUMNS))}")
    summary = None
    if summary_path and Path(summary_path).exists():
        summary = json.loads(Path(summary_path).read_text())
        if summary["rows_output"] != n_csv:
            raise LoadError(f"CSV has {n_csv} rows but pipeline_summary.json says "
                            f"{summary['rows_output']}; rebuild the dataset")
    columns = sql.SQL(", ").join(sql.Identifier(c) for c in header)

    try:
        with conn.transaction():
            conn.execute(sql.SQL("CREATE TEMP TABLE {} (LIKE {}) ON COMMIT DROP").format(
                sql.Identifier(STAGE), sql.Identifier(TABLE)))
            with conn.cursor() as cur:
                copy_sql = sql.SQL("COPY {} ({}) FROM STDIN WITH "
                                   "(FORMAT csv, HEADER true, ENCODING 'UTF8')").format(
                    sql.Identifier(STAGE), columns)
                with cur.copy(copy_sql) as copy, open(csv_path, "rb") as f:
                    while chunk := f.read(1 << 20):
                        copy.write(chunk)
            staged = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(
                sql.Identifier(STAGE))).fetchone()[0]
            duplicates = conn.execute(sql.SQL(
                "SELECT count(*) - count(DISTINCT (model_id, run_init_time_utc, valid_time_utc)) "
                "FROM {}").format(sql.Identifier(STAGE))).fetchone()[0]
            if staged != n_csv:
                raise LoadError(f"staged {staged} rows, CSV has {n_csv}")
            if duplicates:
                raise LoadError(f"{duplicates} duplicate (model, run, valid time) key(s) in CSV")
            conn.execute(sql.SQL("TRUNCATE {}").format(sql.Identifier(TABLE)))
            conn.execute(sql.SQL("INSERT INTO {t} ({c}) SELECT {c} FROM {s}").format(
                t=sql.Identifier(TABLE), c=columns, s=sql.Identifier(STAGE)))
            loaded = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(
                sql.Identifier(TABLE))).fetchone()[0]
            per_model = dict(conn.execute(sql.SQL(
                "SELECT model_id, count(*) FROM {} WHERE in_common_sample "
                "GROUP BY model_id ORDER BY model_id").format(sql.Identifier(TABLE))).fetchall())
            if loaded != n_csv:
                raise LoadError(f"loaded {loaded} rows, CSV has {n_csv}")
            if summary and per_model != summary["common_sample_rows_per_model"]:
                raise LoadError(f"common sample per model {per_model} differs from "
                                f"pipeline_summary.json {summary['common_sample_rows_per_model']}")
    except LoadError:
        raise
    except psycopg.Error as error:
        raise LoadError(f"database rejected the data, nothing changed: {error}") from error
    return {"csv_rows": n_csv, "loaded_rows": loaded, "rejected_rows": n_csv - loaded,
            "common_sample_rows_per_model": per_model}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    args = parser.parse_args(argv)
    try:
        with connect() as conn:
            apply_schema(conn)
            report = load_snapshot(conn, args.csv, args.summary)
    except (LoadError, FileNotFoundError, psycopg.OperationalError) as error:
        print(f"LOAD FAILED (database unchanged): {error}", file=sys.stderr)
        return 1
    print(f"csv rows: {report['csv_rows']}\nloaded rows: {report['loaded_rows']}\n"
          f"rejected rows: {report['rejected_rows']}\n"
          f"common sample rows per model: {report['common_sample_rows_per_model']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
