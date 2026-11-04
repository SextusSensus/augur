# Round 62: Decision-Diversity Substrate

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-62-decision-diversity-substrate.json`

## Question and frozen design

Before training a goal-conditioned selector, does the frozen Round 50 matched
simulation contain enough genuinely different oracle decisions to test one?
Round 62 tests the benchmark only and reads no world-model predictions. Six
explicit, dimensioned objective regimes are evaluated over eight matched groups
(five calibration and three unseen-friction groups), with five actions in each
of 48 decisions. The regimes retain the Round 61 utility form and Round 60
authority identities.

## Results

| Measure | Result | Gate |
|---|---:|---:|
| Oracle decisions | 48 | pass |
| Candidates per decision | 5 | pass |
| World-model prediction reads | 0 | pass |
| Distinct oracle-optimal actions, overall | 2 | fail; required >=3 |
| Distinct actions, calibration / unseen | 2 / 2 | fail; required >=3 each |
| Dominant-action fraction, overall | 60.42% | pass; maximum 70% |
| Groups changing choice across regimes | 8/8 | pass |
| Unique optimum with margin >=0.02 | 83.33% | pass; required >=75% |

Only `fast_chase` (29/48) and `idle` (19/48) were selected. Calibration
counts were 17/13 and unseen-friction counts were 12/6. The minimum finite
winning margin was `0.001483`.

## Interpretation and boundary

Every physical group switches its oracle choice under at least one regime, but
the substrate provides only a binary decision: act quickly or do nothing. This
is a benchmark/substrate limitation, not a failure of the Round 60 world model
and not evidence about a learned policy.

Accepted: the suite is dimensionally valid, identity-bound, deterministic, and
objective-sensitive. Rejected: sufficient decision diversity for a
goal-conditioned selection audit. No selection, planning, policy, hardware,
safety, or deployment authority is granted.

## Identities

- suite identity: `d381a137aaf49cb042720c9f2c0e249774a06bf684b85eaa93b77c171abb836e`;
- checkpoint file SHA-256: `9ba91af5015bc499f38104f8d89f8b1345e649aab67d37377d964460caf2947c`;
- core audit SHA-256: `84af7bf351f2701fdd2c7ec37b76ab2a57213573e97445c11dfd8df8e98333b4`;
- evidence file SHA-256: `7559c863ab2345e994647fdb1567d4e62ac40bff304c3ab047d1e601f93ec6ec`.

## Next falsifiable step

Build and preregister a richer physical task substrate before training a
selector. Add actions and conditions that create at least three genuine oracle
strategies, then rerun these unchanged diversity gates. Do not retune Round 62
objective weights against this rejected evidence.
