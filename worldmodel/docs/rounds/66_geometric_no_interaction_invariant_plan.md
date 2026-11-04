# Round 66 Geometric No-Interaction Invariant Plan

Date preregistered: 2026-08-09  
Status: **preregistered before adapted decision scoring**

## Hypothesis

The Round 65 model's main discrete error is a violation of geometric causality.
When the pusher begins with positive x-axis surface separation, the object is
not moving toward it, and the commanded x velocity is stationary or retreating,
the command cannot cause object displacement, contact, or impulse during this
one-step substrate. Exact no-effect projection should repair idle/retract
reversals without changing approaching-action predictions.

## Frozen invariant

With object half-width `0.040 m` and pusher radius `0.035 m`, define

`gap_x = object_x - 0.040 m - (robot_x + 0.035 m)`.

Project predicted `dx=0 m`, contact probability/event `=0`, and impulse
`=0 N*s` iff all conditions hold:

- `gap_x > 0`;
- object velocity x `>= 0 m/s`;
- commanded velocity x `<= 0 m/s`.

Otherwise return the Round 65 prediction byte-for-byte. This contract is bound
to the exact Round 65 checkpoint identity and Round 63 geometry.

## Frozen gates

1. exact Round 63/64/65 evidence and checkpoint identities;
2. exact geometry, inequality boundaries, projected quantities, and units;
3. all and only eligible idle/retract cases project; all approaching-action
   predictions remain byte-identical;
4. oracle support: eligible trials have no force contact, impulse <=`1e-6 N*s`,
   and absolute displacement <=`1e-4 m`;
5. unchanged calibration/unseen top accuracy >=`0.75/0.60`;
6. unchanged regret and pairwise-order gates from Round 65;
7. unchanged displacement/impulse improvement gates from Round 65;
8. unchanged contact balanced-accuracy and finite/bounded-output gates;
9. wrong geometry/checkpoint identity, nonfinite state, overlapping initial
   geometry, target/friction injection, and changed prediction fields refuse;
10. adapter, projections, decisions, metrics, refusals, and identities reproduce
    while every upstream artifact remains unchanged.

## Claim boundary

Passing accepts one-step target-conditioned selection from a hybrid learned and
geometrically invariant physical outcome model on matched simulation and unseen
friction. It does not grant multi-step, hardware, safety, or deployment claims.

## Planned artifacts

- `src/no_interaction_adapter.py`;
- `configs/round66_geometric_no_interaction_invariant.json`;
- `checkpoints/round-66-no-interaction-contract-v0_1.json`;
- `experiments/66_geometric_no_interaction_invariant_harness.py`;
- `data/round-66-geometric-no-interaction-invariant.json`;
- `docs/rounds/66_geometric_no_interaction_invariant.md`.
