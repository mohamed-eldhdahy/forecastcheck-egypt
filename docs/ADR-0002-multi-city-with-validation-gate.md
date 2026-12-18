# ADR-0002: Multi-city scope with a station-validation gate

Status: accepted (Stage 4, revision 2)

## Context
Multi-city coverage was an original objective. Candidate stations (Alexandria 62318, Luxor 62405,
Hurghada 62463) have not been checked. The Stage 1 audit showed that inventory metadata
alone does not show what observations are really available.

## Decision
Support several locations through a configuration-driven pipeline (`configs/cities.yaml`). A
candidate is included only after passing gates G1 to G8 (project specification, section 6),
with thresholds fixed before looking at its data, using the same code path as Cairo. Cairo
runs through the same checks as the control. A failed location is recorded as rejected and not
included; thresholds are not loosened to rescue it. If no candidate passes, the MVP stays
single-city.

## Alternatives rejected
- Cairo only: drops an original goal.
- Include all four without checks: risks unreliable stations and misleading city comparisons.
- Per-city custom thresholds: makes cities incomparable.

## Consequences
Extra work before scope freeze (V1 to V4). Honest city coverage. Roughly 510 extra forecast
requests per validated city.
