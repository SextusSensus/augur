# Round 361: bounded Taylor time partition

## Result

Accepted: **PASS, 10/10 sealed gates**. Canonical evidence is
`data/round-361-adaptive-taylor-time-partition.json`; package 0.31.0 passes
**34/34** native tests.

## Uncertain-horizon composition

For elapsed interval $D_t=[d^-,d^+]$ and contiguous relative-age cell
$[a_m,b_m]$ of width $w_m$, ABI v31 evaluates the local duration interval

$$
H_m=[\operatorname{clamp}(d^- -a_m,0,w_m),
     \operatorname{clamp}(d^+ -a_m,0,w_m)].
$$

It adds each declared local Taylor increment over $H_m$ to the ABI-v25 baseline.
This Minkowski composition deliberately loses cross-cell duration dependency but
encloses horizons that terminate before, inside, or after each cell. A one-cell
partition exactly reproduces ABI v30.

## Evidence

One-cell independent reference and ABI-v30 reduction pass. Four-cell local Taylor data
analytically shifted from one global quadratic residual trajectory reproduce its
terminal increment and enclose 101 elapsed-time samples across cell boundaries.
Gap, overlap, duplicate order, missing and extraneous cell controls fail atomically.

For a separately declared refinement with exact local $Q,J$ and a fixed curvature
uncertainty, summed local remainder width decreases across one/two/four/eight cells.
The one-cell comparison also contains inherited broad $Q$ uncertainty; therefore this
is explicitly a local-model/refinement diagnostic, not proof that partitioning the same
information always tightens an enclosure.

Hybrid ambiguity abstains. Identity, epoch, frame, units, provenance, calibration,
validity, capacity, nonfinite and aliases are enforced. Identity groups may permute;
cell order inside a group is semantic. Common-basis covariance, 32 byte replays,
allocation scanning, package/C17 checks, five downstream rollback injections, and 34
native tests pass.

## Claim boundary

This establishes bounded composition of caller-declared finite-cell Taylor models. It
does not establish optimal partitions, automatic model derivation, same-information
tightening, general convergence, event localization, derivative truth, perception,
WCET, hardware safety, deployment, or execution authority. The project remains open.
