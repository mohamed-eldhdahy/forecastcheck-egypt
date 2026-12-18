# ADR-0004: No overall metric without a documented weighting

Status: accepted (Stage 4, revision 2)

## Context
City-level performance comparison is wanted. A single "all cities" number is tempting but
depends on weighting, and cities are not independent samples.

## Decision
Location-level MAE, RMSE and bias are primary and always shown with `n_pairs`. Pooling pairs is
not used (weights cities by data completeness). Any combined figure is an equal-weight macro
average, labelled with the number of locations: mean of MAEs, mean of biases, root of the mean
of MSEs. Other weights need a new ADR. No cross-location significance claims in the MVP.
The dashboard location selector is single-select.

## Alternatives rejected
- Pooled pairs: weights by observation count.
- Population or area weights: arbitrary for four stations; implies national coverage.

## Consequences
The dashboard stays honest about what four stations can say. Macro average hides sign
cancellation in bias; the page states it.
