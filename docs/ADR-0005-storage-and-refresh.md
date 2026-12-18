# ADR-0005: Local PostgreSQL, manual refresh, no hosted provider

Status: accepted (Stage 4)

## Context
GitHub Actions runners are ephemeral, so a database started inside a scheduled job does not
persist. No durable hosted location has been chosen or priced.

## Decision
PostgreSQL in Docker on the development machine. Refresh is a manual, repeatable command
(upserts, no duplicates). CI runs tests only. Power BI Desktop reads the local database. The
README describes a reproducible pipeline refreshed on demand, not continuous updating.

## Alternatives rejected
- Scheduled GitHub Actions with in-job database: data lost after each run.
- Hosted free-tier database now: quotas, sleep behaviour and persistence not confirmed.

## Consequences
A public live dashboard is not claimed. Revisit only if a hosting need appears and terms and
quotas have been checked at that time.
