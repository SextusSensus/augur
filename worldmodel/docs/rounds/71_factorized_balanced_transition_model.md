# Round 71: Factorized Balanced Transition Model

Date: 2026-08-09  
Result: **rejected (7/10 gates passed)**  
Evidence: `data/round-71-factorized-balanced-transition-model.json`

## Model

Position, velocity, impulse, and contact heads are independently standardized,
fit, and selected. Fifteen `(source context, depth)` strata receive equal total
training weight; depth and context never enter inference. Each regression head
selects among eight degree/ridge candidates and contact among 24
degree/ridge/threshold candidates using held-source-context folds.

All selected heads use degree 2 and ridge `10`, except contact ridge `0.01`;
contact threshold is `0.25`.

## Results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 69.38% / 58.69% / 49.12% | 68.87% / 53.84% / 37.60% | fail |
| Velocity | 56.41% / 42.70% / 30.56% | 56.84% / 42.05% / 27.33% | fail |
| Impulse | 45.08% / 35.86% / 25.21% | 53.10% / 40.36% / 27.30% | fail |
| Contact balanced accuracy | 100% / 93.47% / 94.43% | 100% / 94.64% / 95.28% | pass |

Full recursive outputs and 100% support at every depth remain intact. Balanced
weighting, factorized selection, strict refusals, causal features, and
reproducibility all pass.

## Scientific interpretation

Factorization and balancing repair shallow-state performance dramatically, but
uniform weighting shifts error toward deep interaction states. The one global
polynomial per quantity must approximate qualitatively different mechanics:
separated/free motion, closing contact, sustained overlap, lateral contact, and
post-impact motion. These regimes are distinguishable from deployed geometry
and relative motion; they should not be represented by hidden depth metadata.

## Claim boundary

No recursive transition authority is accepted because position, velocity, and
impulse each fail at least one unchanged depth-wise gate. Learned planning
remains prohibited.

## Identities

- checkpoint identity: `20da93a9d43202631e9f195bbcda7f9997aa55a91a7c354b79ecbc2eb3bc80c1`;
- checkpoint file SHA-256: `69806649be840d7549e1cea489be4ef27f2fb3c526ac380dc3798a363d0f311a`;
- support identity: `09d7487982d9fbe906b75dbd67b72c3c08a9b80e290a7bb60987439b2d8b13ff`;
- core audit SHA-256: `636cc94097f70c1086779a03bc58fc38ebb9f4aef23e9877abb5832777b92c6b`;
- evidence file SHA-256: `0231a0246e314ef578593af4eb5c96a9e68e9d3665b2f4f4aca7ddb9074df905`.

## Next falsifiable step

Preregister an observable interaction-regime router from signed surface gap,
lateral separation, relative velocity, and commanded closing displacement.
Fit quantity heads within source-populated regimes, use no depth/context labels
at inference, retain a global fallback where a regime lacks support, and rerun
the unchanged depth-wise gates.
