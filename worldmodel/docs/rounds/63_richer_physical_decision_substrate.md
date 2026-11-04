# Round 63: Richer Physical Decision Substrate

Date: 2026-08-09  
Result: **rejected (6/10 gates passed)**  
Evidence: `data/round-63-richer-physical-decision-substrate.json`

## Question

Can varied approach geometry and seven command intensities produce three or
more oracle-optimal strategies under the unchanged Round 62 objective suite?

## Result

The simulator produced genuine mechanical variation: every context contained
six distinct `(contact, displacement, impulse)` outcome signatures, all 56
trials had matched resets, and every one of the 48 decisions had a unique
optimum with margin above `0.02`. Nevertheless, selection remained binary.

| Role | `fast_push` | `idle` | Distinct actions | Dominant fraction |
|---|---:|---:|---:|---:|
| Calibration | 25 | 5 | 2 | 83.33% |
| Interpolation | 15 | 3 | 2 | 83.33% |
| Overall | 40 | 8 | 2 | 83.33% |

The failed gates were overall/role diversity, dominance control, and nonbinary
strategy coverage. Determinism, identity binding, matched construction,
physical outcome diversity, margin quality, and refusal behavior passed.

## Scientific interpretation

Round 63 distinguishes outcome diversity from decision diversity. Adding more
speeds and approach angles creates different physical consequences, but the
frozen objective still rewards unbounded positive-x progress linearly. Within
that preference geometry, intermediate commands are dominated: when progress
is worthwhile, the fastest push wins; when costs dominate, idle wins.

This result should not be repaired by tuning action velocities or the rejected
weights. A robotics task requires goal semantics such as target pose, terminal
error, overshoot, force/impulse limits, obstacle clearance, or time budget.
Those create physically meaningful reasons for controlled actions to beat both
maximum effort and inaction.

## Claim boundary

Accepted: the matched substrate contains at least six distinct physical outcome
signatures per context. Rejected: it is an adequate decision-diverse benchmark
under the Round 62 monotone progress objective. No selector, planner, policy,
hardware, safety, or deployment authority is granted.

## Identities

- Round 62 suite identity: `d381a137aaf49cb042720c9f2c0e249774a06bf684b85eaa93b77c171abb836e`;
- core audit SHA-256: `7b5ab6b494fcd1366cb0c8d5e3aee6280fbde777f18d9e76bea726f3d217a58f`;
- evidence file SHA-256: `522d2dbed3b962776f057bdee3c4af6e558f913b24ca519cbdb074ae5b542d30`.

## Next falsifiable step

Preregister a dimensioned target-state objective with terminal position error,
overshoot, contact/impulse, and effort terms. Audit the existing frozen Round 63
outcomes under target displacements chosen independently of those outcomes.
Require cautious, steady, fast/oblique, and idle behavior where physically
appropriate before training a goal-conditioned selector.
