# ADR-0001: Data scope (models, variable, run, horizons, window)

Status: accepted (Stage 4)

## Context
Stage 1 and 3 evidence: both models are archived in the Open-Meteo Single Runs API; GFS only
from 2026-04-02; ECMWF IFS from 2024-03-14. Cairo results exist for this scope.

## Decision
Models `ecmwf_ifs` and `gfs_global`; 2 m temperature only; one 00 UTC run per day; horizons
1 to 24, 25 to 48, 49 to 72 h; runs 2026-04-02 to 2026-12-12; observations to 2026-12-15.

## Alternatives rejected
- All four daily cycles: four times the requests, no new question answered.
- More variables (wind, rain): different error metrics and observation quality; out of MVP.
- ECMWF-only longer history: would break the like-for-like comparison with GFS.

## Consequences
Results are comparable across locations. The window covers about 8 months, so seasonal claims
are limited to April to December 2026.
