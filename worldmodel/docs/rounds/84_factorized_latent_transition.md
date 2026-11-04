# Round 84: Factorized Latent-Conditioned Transition

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-84-factorized-latent-transition.json`

## Architecture

Round 84 keeps Round 83's exact causal post-probe population and factors the
model into continuous displacement/velocity/impulse regression and a class-
balanced logistic contact head. The continuous latent model includes bounded
latent interactions and is blended with an observable baseline. Selection
holds out complete source friction values and ranks only candidates that
preserve every held fold.

The frozen choice uses ridge `1.0`, a `0.5` latent blend, contact ridge `0.01`,
and contact threshold `0.5`. Twenty continuous candidates are feasible.

## Results

- source aggregate improvement: `15.73%`;
- worst source-fold change: `3.19%` improvement;
- untouched aggregate improvement: `14.82%`;
- worst source-fold contact balanced accuracy: `0.700`;
- untouched contact balanced accuracy: `0.803`;
- shuffled-latent error increase: `20.82%`.

Every untouched continuous quantity improves: normalized changes range from
`-2.64%` to `-22.42%`; contact error improves `38.46%`. All lineage, causal
population, isolation, robust-selection, preservation, contact, ablation,
runtime-loading, refusal, and independent reproducibility gates pass.

## Scientific interpretation

Round 83 did not falsify the causal representation; it falsified an unsuitable
shared linear head. Factoring the discontinuous contact event from continuous
dynamics and limiting latent reliance produces improvement across every held
mechanism and all untouched quantities. The causal fingerprint now affects
physical prediction, not only mechanism decoding.

## Accepted claim and boundary

Round 84 accepts **factorized causal-latent teacher-forced transition
authority** on post-probe factorial simulation. The checkpoint is loadable by
the runtime and Round 75 remains an immutable fallback. Inputs are still
teacher-forced observations. No closed recursion, planning, policy, real-probe
safety, hardware, or deployment authority follows.

## Next falsifiable step

Audit closed recursive post-probe rollouts using only the Round 84 model's
predicted child states and contact outputs. Compare against persistence and the
observable-only factorized baseline at each depth, preserve one-step authority,
and keep external mechanisms sealed until recursion rules freeze.
