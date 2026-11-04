# Round 78 Iterative On-Policy Aggregation Plan

Date preregistered: 2026-08-09  
Status: **preregistered before iteration or unseen inspection**

## Hypothesis

Small, regenerated on-policy updates can reduce recursive exposure error without
the teacher-forced damage caused by Round 77's one-shot 25% mixture.

## Frozen iteration

Start from the exact accepted Round 75 checkpoint. Run at most three source-only
iterations. At iteration `k`:

1. execute a complete closed rollout on the five source contexts using the
   currently accepted checkpoint;
2. construct one generated input per source branch from those current closed
   states and memory;
3. refit the fixed Round 73 head architectures on 90% teacher and 10% current
   generated weight per source `(context, depth)` stratum;
4. reapply the exact Round 75 velocity scale vector;
5. evaluate teacher-forced preservation and closed-source metrics.

An update is accepted only if teacher source authority passes, no quantity RMSE
degrades more than 5% from Round 75, contact accuracy degrades at most 0.02,
support is complete, and the worst closed-source position/velocity/impulse RMSE
ratio improves by at least 1% relative to the current accepted checkpoint.
Otherwise roll back, terminate iteration, and retain the prior checkpoint.

Iteration count, stopping, and checkpoint selection use source data only. The
unseen contexts are read once after the final accepted iteration is frozen.

## Frozen gates

1. exact Round 67/68/73/75/76/77 lineage, initial identity, update fraction,
   maximum iterations, head identities, targets, scales, router, schema, units;
2. every attempted iteration regenerates exactly 1,995 current-policy source
   inputs with no simulator or unseen reads;
3. every accept/rollback and termination exactly follows the frozen constraints;
4. final teacher-forced source and unseen metrics retain Round 75 authority and
   non-degradation limits;
5-9. exact Round 76 support, closed position, velocity, impulse,
   contact/error-growth, and planning agreement/regret gates;
10. stale-state reuse, skipped rollback, changed update/head/target/scale,
    unseen selection, metadata, nonfinite input, incomplete output, and
    unsupported continuation refuse; iteration trace and final audits reproduce
    in-process and in a child process while upstream remains unchanged.

## Claim boundary

Passing accepts closed three-transition rollout and simulated planning-
evaluation authority on this frozen benchmark only. It does not accept policy
execution, real hardware, safety, broad robotics, or deployment.

## Planned artifacts

- `configs/round78_iterative_on_policy_aggregation.json`;
- `checkpoints/round-78-on-policy-model-v0_1.json`;
- `experiments/78_iterative_on_policy_aggregation_harness.py`;
- `data/round-78-iterative-on-policy-aggregation.json`;
- `docs/rounds/78_iterative_on_policy_aggregation.md`.
