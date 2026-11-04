# Round 161: Resolution-Grounded Near-Duplicate Isolation

Date: 2026-08-10  
Decision: accepted, 9/9 gates  
Training calls: 0

## Research question

Can cross-role leakage be hidden by perturbing a copied physical trajectory just
enough to change its cryptographic hash? Round 161 rejects programs that are
indistinguishable within one declared measurement-resolution unit.

## Dimensioned contract

| Quantity | Resolution |
|---|---:|
| position | `0.001 m` |
| velocity | `0.001 m/s` |
| action | `0.001 m/s` |
| time | `0.001 s` |
| normal impulse | `0.0001 N*s` |

For components \(x_k,y_k\) with dimension-matched resolution \(\rho_k\),

\[
d_\infty(x,y)=\max_k\frac{|x_k-y_k|}{\rho_k}.
\]

The initial metric covers initial robot/object position and object velocity. The
trajectory metric covers every position, velocity, action, duration, and impulse
across nine transitions. A contact mismatch gives infinite distance. Cross-role
programs are compared only when their mechanism fingerprints are identical.
Either distance less than or equal to the fixed `1.0` threshold is refused.

## Evidence

- cross-role same-mechanism pairs: `294`;
- minimum initial distance: `163.0` resolution units;
- minimum trajectory distance: approximately `235.0` units;
- near initial/trajectory pairs: `0/0`;
- `0.5` and exactly `1.0` unit perturbations: rejected;
- `1.1` unit perturbation: accepted;
- renamed trajectory translated by `0.5` position unit: rejected;
- same-role reused initial state: accepted;
- zero/nonfinite resolution, changed threshold, and broadened scope: rejected;
- source deletion, relocation, and byte-identical reproduction: passed.

Readiness identity: `a5c8bc2466dd309e`.

Records remain streamed, but one normalized summary is retained per program and
pairwise comparison is \(O(P^2)\). Large-corpus scaling is not yet established.

## Boundary and next proof

Accepted claim: cross-role same-mechanism programs within one producer-declared
measurement-resolution unit are refused for initial state and full trajectory.

Not accepted: hardware-attested resolution, scalable nearest-neighbour search,
cross-mechanism distance, a nonempty sealed future-test role, training,
evaluation, simulation eligibility, or hardware approval.

Round 162 should establish a checksum-bound future-test role that is split-
audited but inaccessible to recipe resolution and training. Opening it must be
a separate evaluation-only action that grants no training or deployment status.
