# Round 83: Latent-Conditioned Transition Prediction

Date: 2026-08-09  
Result: **rejected (8/10 gates passed)**  
Evidence: `data/round-83-latent-conditioned-transition.json`

## Experiment

Round 83 compares paired standardized ridge transition models on 2,688 causal
post-probe transitions. Both receive the same observable state, action,
relative geometry, and history depth. Only the candidate receives the frozen
16-coordinate Round 82 probe fingerprint. Every source validation fold holds
out an entire friction value; the three interpolation friction values remain
sealed until both ridge choices freeze.

The causal population contains 1,680 source and 1,008 untouched transitions.
The calibration transition is used once per context to construct the latent
and never appears as its own prediction target. No sibling outcome, friction,
context identity, role, or external target enters inference or selection.

## Results

- source aggregate improvement: `5.12%` (passes `5%`);
- worst source-fold improvement: `-4.21%` (fails required `+2%`);
- untouched aggregate improvement: `8.26%` (passes `5%`);
- unseen contact balanced accuracy: `0.597` (fails required `0.70`);
- shuffled-latent source error increase: `10.31%` (passes `5%`);
- no untouched physical quantity degrades more than `0.04%`.

Eight gates pass. The worst-fold preservation and contact-authority gates fail.

## Interpretation

The causal probe representation adds predictive information: it improves mean
source and untouched aggregate errors and loses value when shuffled. But one
global linear multi-output map cannot use it robustly across every mechanism.
The regression contact score is also an inadequate model of the discontinuous,
imbalanced contact event. Mean improvement cannot override these failures.

## Decision and boundary

Round 83 accepts **no latent-conditioned transition authority**. Its checkpoint
is diagnostic only. Round 75 remains the accepted teacher-forced fallback and
is byte-identical. No recursive, planning, policy, hardware, safety, or
deployment claim follows.

## Next falsifiable step

Preregister a factorized model: separate continuous dynamics heads from a
class-balanced contact classifier, with bounded latent interactions and
whole-friction robust selection. Require every held friction fold to improve or
remain within a strict preservation bound before opening untouched mechanisms.
