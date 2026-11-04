# Round 196 - Source-Session Contamination Breakdown Plan

## Purpose

Nominal cluster-bootstrap stability does not measure robustness to corrupted or
heterogeneous sessions. This round estimates an empirical breakdown curve for
the complete Round 194 selector.

## Contamination mechanisms

For each source session in turn and each preregistered contamination fraction:

- `location_shift`: add a large fixed displacement to the selected context
  records in all four normalized physical coordinates;
- `bridge_injection`: replace selected records by the midpoint of the global
  coordinate marginals, creating artificial density between components.

The source-session placement and selected record prefix are deterministic. The
selector is rerun from scratch after every perturbation.

## Breakdown event

A run breaks when any of the following occurs:

1. parameter selection fails closed;
2. the selected component count differs from baseline;
3. any coordinate scale, connectivity radius, or support radius changes by more
   than 25% relative to baseline.

For each mechanism and contamination fraction, report the fraction of session
placements that break. The empirical 50% breakdown fraction is the smallest
contamination level whose break frequency is at least 0.5. This is a diagnostic,
not a required claim of robustness.

## Boundary

The audit reads source sessions only and cannot alter the baseline artifact.
Its contamination families are analytical and incomplete. Detecting fragility
does not fix it, and no audit result grants runtime or physical authority.
