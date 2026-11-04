# Round 82 Causal Calibration-Probe Plan

Date preregistered: 2026-08-09  
Status: **preregistered before probe scoring or external inspection**

## Hypothesis

A short executable action prefix can expose enough observable response to
identify episode physics without aggregating an exhaustive counterfactual tree.

## Frozen candidates and observations

Enumerate every action sequence of length 1, 2, and 3 from the seven Round 81
actions: exactly `7 + 49 + 343 = 399` candidates. For a candidate sequence,
follow only its causal branch in each context. After each executed transition,
construct the exact Round 80 eight-coordinate latent from that transition's
action, pre/post state, contact, impulse, and duration. Aggregate only the 1-3
causal observations by median and IQR. No sibling or unexecuted branch may
contribute.

## Frozen source selection

For every probe, select its audit-only ridge decoder using whole-source-friction
folds and ridge `{0.01,0.1,1,10,100}`. A probe is identifiable when held mean
absolute error <=0.20 and worst <=0.30. Rank identifiable probes by:

1. shorter sequence length;
2. lower worst held error;
3. lower mean held error;
4. lower maximum kinetic energy;
5. lower mean cumulative impulse;
6. lower cumulative action norm;
7. lexicographic action tuple.

If none is identifiable, retain the best diagnostic candidate but accept no
probe. External friction outcomes are read only after sequence and decoder ridge
are frozen.

## Frozen gates

1. exact Round 63/80/81 lineage, 399 candidates, action map, duration, latent
   equations, aggregation, fold, cost, ordering, units, and identity;
2. every candidate/context fingerprint uses exactly its own length transitions,
   exact tree continuity, and zero sibling/unexecuted reads;
3. selected probe exactly matches feasibility and ranking, with no external
   selection read;
4. selected held-friction mean/worst error <=0.20/0.30;
5. untouched unseen mean/max error <=0.25/0.40;
6. geometry-averaged predicted friction Spearman rho >=0.80 across all eight
   friction values;
7. selected probe maximum energy <=0.30 J, cumulative impulse <=1.0 N s, action
   norm <=3.0 m/s, and duration <=0.6 s;
8. the same-length all-idle probe has at least 30% higher held mean error, and
   reversing the selected sequence (when length >1) increases error by >=10%;
9. geometry-only held mean error is >=20% worse than the selected fingerprint;
10. unknown/empty/overlong probe, wrong order/identity/duration, missing
    transition, noncausal sibling injection, nonfinite state, negative impulse,
    metadata injection, and changed latent schema refuse; candidates,
    selection, external predictions, costs, ablations, and identities reproduce
    in a child process while upstream remains unchanged.

## Claim boundary

Passing accepts a simulated causal calibration probe and online episode-physics
identifiability on the factorial benchmark. It does not establish probe safety
on real hardware, latent-conditioned transition gains, closed rollout,
planning, policy, or deployment.

## Planned artifacts

- `src/calibration_probe.py`;
- `configs/round82_causal_calibration_probe.json`;
- `checkpoints/round-82-calibration-probe-v0_1.json`;
- `experiments/82_causal_calibration_probe_harness.py`;
- `data/round-82-causal-calibration-probe.json`;
- `docs/rounds/82_causal_calibration_probe.md`.
