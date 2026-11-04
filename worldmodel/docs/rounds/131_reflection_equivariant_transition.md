# Round 131: Reflection-Equivariant Transition

Date: 2026-08-09  
Result: **rejected; 7/8 gates passed**  
Evidence: `data/round-131-reflection-equivariant-transition.json`

Round 131 applies the exact two-element reflection-group average to the frozen
Round 126 passive-decay transition. It performs no training, reads no goals or
outcomes during inference, and keeps the original twelve-program authority
population so the model intervention is isolated.

The construction is exactly equivariant: maximum prediction, double-action,
and double-payload reflection errors are all `0.0` across 432 audited inputs.
Every source-depth physical, regret, and ranking authority also passes.

The checkpoint is nevertheless rejected because the sealed external-depth gate
fails. The clearest miss is joint-transfer normalized regret at depths 8 and 10
(`0.15126` and `0.14338`, with the frozen maximum `0.15`); held-out velocity
depth-4 regret is `0.17657`. Exact symmetry therefore cannot yet be treated as
a valid physical prior for the existing asymmetric transfer population.

This is a scientific rejection, not an implementation failure. The group
average proves exact model-level symmetry but can smooth real substrate or data
asymmetry. Round 132 must collect a genuinely paired `+/-0.06 m/s` lateral-
velocity population and separate simulator asymmetry from predictor error
before any further model repair or controller execution.
