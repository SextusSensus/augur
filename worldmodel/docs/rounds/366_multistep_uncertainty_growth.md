# Round 366: multistep uncertainty growth

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-366-multistep-uncertainty-growth.json`; package 0.36.0 passes
**39/39** native tests.

## Why marginal width is insufficient

Axis reduction preserves the Q and J interval hulls exactly, so calling their width
difference “reduction inflation” would always report zero. Yet reduction admits
previously impossible combinations of Q and J. ABI v36 therefore separates:

1. physical coordinate radii, taken directly from each certified reduced affine set;
2. representation-risk radii, an upper bound on exposure caused by discarded
   correlations.

Across a cell of width $w$, the second quantity follows

$$
E_Q^+=E_Q+wE_J+\Delta_Q,\qquad E_J^+=E_J+\Delta_J,
$$

where $(\Delta_Q,\Delta_J)$ are the newly boxed discarded radii. The reported metric

$$
I=E_Q/q_*+E_J/j_*
$$

is dimensionless because its scales are the finite positive ABI v34 velocity and
acceleration scales. It is a conservative exposure bound, not an exact volume change.

## Evidence

The verifier independently reconstructs every partition prefix in `cell_order`, checks
the recurrence, and recomputes physical radii from generator sums. Zero reduction gives
zero representation risk. A nonzero transaction grows the risk bound at every prefix
while retaining separate physical widths. A zero threshold marks prefixes unusable and
withholds publication while the nested physical certificate remains accepted.

Hybrid ambiguity, order/cell/frame/unit/provenance mutations, invalid thresholds,
nonfinite values, capacity, and shallow/deep aliases are controlled atomically. Source
permutation, 32 byte-identical replays, allocation inspection, package metadata,
strict C17/C++17 compilation, and all 39 regressions pass. Timing is empirical only.

## Claim boundary

This establishes bounded multistep accounting for one frozen partition and reduction
scheme. It does not establish tight representation loss, stochastic calibration,
optimal reduction schedules, arbitrary-horizon stability, global trajectory existence,
WCET, hardware safety, deployment, or execution authority. The overall project remains
open.
