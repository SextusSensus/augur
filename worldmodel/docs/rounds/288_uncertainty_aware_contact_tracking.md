# Round 288: uncertainty-aware structured contact tracking

## Result

**PASS — 10/10 sealed gates. Structured contact tracking accepted.**

The tracker maps noisy point/normal/gap detections into persistent contact
identities using body-local anchors, covariance-normalized global assignment,
bounded missed-frame persistence, and explicit near-tie refusal.

## Evidence

- Fifty moving-body frames with three lifecycle identities: zero swaps.
- Three-frame occlusion reacquires the original identity.
- A vanished track expires; a later distinct contact receives a new deterministic
  identity.
- Detection-order error: zero.
- World-frame error: `4.44e-16`.
- Declared three-sigma position coverage: 100%.
- Position standard deviation contracts from `0.005` to `0.00286`.
- Normal norm error: zero; gap output is a conservative nonnegative lower bound.
- A deliberately near-equal association is marked ambiguous and emits no
  physical contact.

## Boundary

This accepts inference from structured detections with declared uncertainty. It
does not extract detections from cameras, tactile arrays, force sensors, or point
clouds; validate real sensor noise; solve arbitrary clutter; or authorize robot
execution.
