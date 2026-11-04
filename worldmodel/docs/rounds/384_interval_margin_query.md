# Round 384: interval margin query

## Result

**PASS.** ABI v48 classifies a declared lower-bound predicate over certified coordinate
intervals into robust satisfaction, robust violation, indeterminacy, or no query.

## Logic and verified boundaries

For predicate $m\ge b$:

- $m^-\ge b$: definitely satisfied;
- $m^+<b$: definitely violated;
- otherwise: indeterminate;
- absent interval: no query.

Native receipt-derived tests establish that equality at the lower endpoint is satisfied,
one ulp above that lower endpoint is indeterminate, and one ulp above the upper endpoint
is violated. No epsilon or approximate comparison is used.

## Evidence

- all nine exact-source lower-endpoint equality queries are satisfied;
- geometric-only source classification remains visible;
- one limited-capacity state produces no query rather than indeterminate;
- unit, coordinate, nonfinite threshold, unknown state, evidence, certificate, and alias
  failures are atomic;
- 51/51 native/C17 tests;
- no action, hardware, or execution authority.

Implementation: `native/worldmodel_interval_margin_query.cpp`. Verifier:
`experiments/384_interval_margin_query_harness.py`. Receipt:
`data/round-384-interval-margin-query.json`.

## Claim boundary

ABI v48 proves only the logic of one scalar predicate over a supplied interval. It does
not prove the coordinate is a valid collision margin, combine hazards, select actions, or
authorize motion.

