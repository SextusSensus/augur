# Round 133: Contact-Asymmetry Localization

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-133-contact-asymmetry-localization.json`

Round 133 tests 108 matched cases and 864 simulator branches across
`speed_ramp`, `idle_constant`, and `retract_constant`. It reverses positive and
negative execution order, repeats identical-sign branches, and runs pair members
in separate processes under the bridge's sole exposed deterministic solver
configuration.

Same-sign repeatability error is exactly `0.0` for both signs. Pair-order and
fresh-process sensitivity are also exactly `0.0`. The reflected terminal error
is unchanged (`0.05031` RMSE, maximum `0.77598`) whether positive or negative is
executed first or whether each branch receives its own process. Hidden world
state, incomplete reset, and Python-process lifetime are therefore ruled out.

The violation is contact-linked and stable. `speed_ramp` reflection RMSE is
`0.08715`, compared with `0.00043` for idle and `0.00003` for retract. Error
increases with friction: `0.02172`, `0.04276`, and `0.07277` at friction
`0.20`, `0.65`, and `0.95`. Forty-three of 108 cases first diverge during phase
zero; 65 have no exact contact-telemetry divergence.

This establishes a deterministic substrate residual under the current solver,
but not a universal physical asymmetry. The bridge exposes only one solver
configuration, so Round 134 must introduce a controlled diagnostic adapter for
solver iterations and friction formulation. Only residuals stable across that
ensemble may be considered physical training targets.
