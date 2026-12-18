# ADR-0003: Cairo Stage 3 results are the frozen benchmark

Status: accepted (Stage 4, revision 2)

## Context
Stage 3 produced reviewed Cairo results, including one documented observation exclusion and
two reviewed-and-kept hours.

## Decision
Do not edit Stage 3 reports, figures, datasets, exclusion files or code behaviour for Cairo.
The database-backed pipeline must reproduce the Stage 3 metrics to within rounding. The closing
commit is tagged (`stage3-cairo-benchmark`).

## Alternatives rejected
- Recompute Cairo with the new pipeline and overwrite: removes the independent check.

## Consequences
A mismatch between database and benchmark is treated as a pipeline bug first. Refactoring for
multi-city must keep Cairo outputs identical.
