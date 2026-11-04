# Round 144 Plan: Probe-Space Anchor Source Acquisition

Date: 2026-08-09  
Status: preregistered before implementation

## Question

Can the Round 143 anchor design be materialized as a deterministic, auditable
full-rollout source population without leaking future validation outcomes or
collapsing the cone-specific acquisition strata?

## Frozen acquisition design

- Cone-off friction anchors:
  `{0.15,0.18,0.185,0.19,0.195,0.20,0.22,0.23,0.25}`.
- Cone-on friction anchors:
  `{0.15,0.185,0.19,0.20,0.215,0.235,0.25}`.
- Solver iterations: `{50,150,300}`; iteration remains a robustness dimension,
  not an anchor-selection dimension.
- Reuse the frozen Round 135 program, geometry, reflection, initialization, and
  target schemas. Generate only setting-anchor combinations authorized above.
- Independently regenerate the complete population and require byte identity.

## Role and leakage rules

- Round 144 performs source acquisition and structural validation only; it does
  not fit or select an outcome or uncertainty model.
- Retain every causal input, dimensioned state transition, contact quantity,
  initialization acknowledgement, provenance record, and reflection pair.
- Reserve off-grid frictions `{0.1775,0.2075,0.2275}` for a later sealed
  validation population. They are not Round 143 candidates and must not be
  generated, read, or used for selection in Round 144.
- Model-fit versus conformal-calibration roles for acquired anchors will be
  preregistered only after population integrity and regime coverage are known.

## Frozen gates

- exact Round 143 evidence lineage and anchor identities;
- complete cone-specific anchor-by-iteration rollout factorial with no
  unauthorized cone-friction combinations;
- all effective solver initializations acknowledged;
- exact reflection pairing and finite dimensioned physical records;
- exact independent-regeneration byte identity;
- zero sealed-friction, model-training, model-selection, goal, or controller
  reads;
- immutable upstream evidence and source generators.

Passing Round 144 authorizes a source dataset only. It does not establish
predictive accuracy, calibrated uncertainty, planning, control, or deployment
authority.

