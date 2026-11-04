# Round 287: atomic temporal transition replay

## Result

**PASS — 10/10 sealed gates. Temporal structured-observation state accepted.**

The temporal-world and reconciliation source hashes are unchanged from Round
286, which remains immutable 9/10 negative evidence. A fresh 50-step rollout
reproduces births `A,B,A`, releases `A,B`, zero positive temporal energy, zero
negative dissipation, and `1.73e-18` memory tangency residual.

## Atomic refusal

A one-contact cross-check requires two bounded active modes. Setting the explicit
bounded resource budget to one produces this causal chain:

`abstained_mode_budget -> abstained_crosscheck_unavailable ->
abstained_temporal_contact_transition`.

No next world is returned. Step, time, pose, velocity, active identities, and
stored contact energy in the prior world remain unchanged.

## Accepted boundary

The system now supports atomic temporal physical reasoning from structured
contact observations, including changing frames, birth, retention, release,
re-entry, and complete separation. It does not discover contacts or identities
from raw sensors, model observation uncertainty, or authorize hardware action.
