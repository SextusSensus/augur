# Round 81 Factorial Mechanism Dataset Plan

Date preregistered: 2026-08-09  
Status: **preregistered before simulator generation or latent evaluation**

## Hypothesis

Independently crossing friction and geometry will remove the mechanism-layout
confounding that prevented Round 80's observable fingerprint from identifying
episode physics.

## Frozen factorial protocol

Reuse the exact isolated PyBullet bridge, object/pusher parameters, fixed step,
settling, seven actions, `0.2 s` transition duration, and exhaustive horizon-3
tree from Round 67.

- source friction: `{0.10, 0.30, 0.55, 0.80, 1.10}`;
- untouched interpolation friction: `{0.20, 0.65, 0.95}`;
- surface gap: `{0.01, 0.03} m`;
- lateral offset: `{-0.018, 0.000, 0.018} m`.

Every friction is crossed with all six geometry combinations. This yields 30
source contexts, 18 interpolation contexts, 48 total contexts, 57 pre-action
nodes and 399 branches per context, and exactly 19,152 transition records.

## Frozen generation gates

1. exact Round 63/67/80 lineage, simulator identity/protocol, parameters,
   factors, actions, ordering, duration, horizon, units, and context identities;
2. exact factorial balance and row/node/depth counts in both roles;
3. all sibling actions share the identical pre-state and every non-root state
   exactly equals its parent post-state;
4. every state/outcome is finite, impulse nonnegative, action bounded, energy
   <=20 J, and physics-step/time semantics exact;
5. no model, objective, goal, utility, or external target participates in
   simulation or role assignment.

## Frozen latent re-audit

Reuse the exact Round 80 latent equations and aggregation. Select the audit-only
friction ridge decoder by leaving out one complete source friction value (all
six geometries) at a time. Rank ridge `{0.01,0.1,1,10,100}` by worst held-
friction absolute error, mean error, then larger ridge. Refit on all source
episodes and evaluate the untouched interpolation frictions.

6. source held-friction worst error <=0.30 and mean <=0.20;
7. unseen mean error <=0.25 and maximum <=0.40;
8. geometry-averaged predicted friction has Spearman rho >=0.80 over all eight
   friction values;
9. shuffled labels increase held mean error >=50%, action/contact/impulse
   removal >=20%, geometry-only held error >=20% worse than full latent;
10. malformed factor/context/history/state, duplicate/missing combination,
    changed simulator/schema/equation/unit, nonfinite outcome, and excessive
    action refuse; generation, continuity, latents, decoder, ablations, and
    identities reproduce in an independent child process while upstream stays
    unchanged.

## Claim boundary

Passing accepts a factorial simulated mechanism dataset and observable latent
identifiability on it. It does not accept latent-conditioned transition gains,
closed rollout, planning, policy, hardware, safety, or deployment.

## Planned artifacts

- `configs/round81_factorial_mechanism_dataset.json`;
- `experiments/81_factorial_mechanism_dataset_harness.py`;
- `data/round-81-factorial-mechanism-dataset.json`;
- `docs/rounds/81_factorial_mechanism_dataset.md`.
