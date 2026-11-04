# Round 101: Quantity-Specific Terminal Heads

Date: 2026-08-09  
Result: **not accepted (9/10 gates)**  
Evidence: `data/round-101-quantity-specific-terminal-heads.json`

Round 101 reuses the sealed Round 99 population and composes a state-only head
with a state-and-mechanism head. Four physically interpretable output masks,
two base penalties, and three mechanism penalties form 24 preregistered
candidates. Selection uses source leave-one-friction-out folds only.

The selected candidate uses the `velocity_impulse` mask and base/mechanism
ridge `100/100`. Two candidates satisfy all source feasibility constraints.
The selected model achieves source/untouched aggregate physical error
`0.20723/0.21248`. Removing current state worsens source error by `24.34%`;
removing mechanism conditioning worsens it by `12.57%`. Thus the factorized
architecture repairs the conflicting dependence failure from Round 100.

The ranking gate fails. Source/untouched normalized regret is
`0.17471/0.20318`, and untouched Spearman rho is `-0.02943`. Accurate average
terminal-coordinate prediction is therefore not sufficient to preserve the
small within-group differences that determine candidate ordering.

No quantity-specific ranking or deployment authority is accepted. The next
experiment should train directly on paired within-state outcome differences,
while retaining the accepted factorized absolute-outcome heads as an auxiliary
physical-consistency objective.

Evidence SHA-256:
`eea821079f71893d3081e7ffb20fb50a74bada766066f41816ce8c1a9c269269`.
