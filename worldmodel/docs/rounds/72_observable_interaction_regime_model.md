# Round 72: Observable Interaction-Regime Model

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-72-observable-interaction-regime-model.json`

## Model

A deterministic router assigns each transition exactly once to `lateral_clear`,
`overlap`, `separating`, `closing`, or `separated_nonclosing`. Routing uses only
deployed geometry, object velocity, action, and duration: signed surface gap,
lateral clearance, and commanded closure. It receives no sequence depth,
dataset context, friction label, goal, or oracle outcome.

Each source-populated regime receives separately fitted position, velocity,
impulse, and eligible contact heads using the frozen Round 71 model family and
hyperparameters. Every regime had 5 source contexts and at least 78 rows, so
all regression specialists were enabled. The two single-class regimes retain
the global contact head under the preregistered fallback rule.

## Results

| Quantity | Calibration improvement by depth 0/1/2 | Unseen improvement by depth 0/1/2 | Gate |
|---|---|---|---|
| Position | 83.23% / 72.37% / 69.78% | 83.18% / 62.05% / -37.81% | fail |
| Velocity | 65.85% / 52.99% / 48.47% | 70.20% / 43.64% / -40.43% | fail |
| Impulse | 57.58% / 48.95% / 46.40% | 75.26% / 53.53% / 47.00% | pass |
| Contact balanced accuracy | 100% / 97.74% / 97.08% | 100% / 92.66% / 94.45% | pass |

Routing, source populations, fallbacks, full recursive support, finite outputs,
strict refusals, schema lineage, deterministic serialization, and unchanged
upstream evidence all pass. The checkpoint is deployable as an experimental
predictor, but it has not earned recursive transition authority.

## Scientific interpretation

Observable regime routing is valuable: it improves every calibration metric
and most unseen shallow metrics over Round 71. The sharp unseen depth-2 reversal
for position and velocity shows that a single memoryless expert inside each
coarse regime still aliases materially different transition histories. Current
state geometry can identify interaction type, but not every latent consequence
of prior impacts and sustained contact.

This is evidence for adding physically meaningful temporal state, such as
contact phase or accumulated interaction history inferred from observations.
It is not evidence for exposing tree depth, simulator identity, or friction
metadata to inference.

## Claim boundary

No recursive planning authority is accepted because two unchanged depth-wise
gates fail. Round 68 remains an oracle benchmark, not a learned planner.

## Identities

- core audit SHA-256: `10923ffba38bfa782d6865c9a4462f60fde09899663e3caa825cc6600ef699f8`;
- checkpoint file SHA-256: `cfda43c6ab42ff40da0df86420d986b8e8e09a79ff565d788c85429f3ab9d393`;
- evidence file SHA-256: `582a2a6b506180ea2dc28c9369e60df7a78c6f4631f919c58e6fe0bf7ebb6e53`.

## Next falsifiable step

Preregister an observable temporal contact-state representation derived only
from prior predicted/observed states and actions. Compare it with the frozen
memoryless regime model on the same splits and unchanged depth-wise gates;
require improvement at unseen depth 2 without degrading shallower authority.
