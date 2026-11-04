# Round 118 Plan: Inertial Phase Transition

Date preregistered: 2026-08-09  
Status: physical anchor, candidates, splits, and gates frozen; no fit evaluated

Round 118 preserves Round 117's depth-balanced rows, phase/contact feature map,
whole-friction source folds, four regularization candidates, selection order,
transfer partitions, and every-depth authority gates. It changes only the
additive physical reference.

For valid chunk duration `T = valid_chunk_length * 0.2 s`, the baseline is

`delta_position = current_velocity * T`

`terminal_velocity = current_velocity`

`contact_impulse = 0`.

This is the exact constant-velocity, no-contact solution. The learned residual
represents damping, action, contact, geometry, and identified-mechanism effects.
The baseline consumes only current velocity and valid chunk length; the residual
uses the same goal-independent phase-aware physical features as Round 117.

Candidate selection and acceptance are unchanged. Source physical error and
ranking regret must pass independently at terminal depths 4, 8, and 10. Every
held-out velocity, friction, and joint depth must also pass physical error,
regret, and Spearman gates. Closed recursion remains locked regardless of this
round's result.
