# Round 31: Invariant-Aware Source Support

Date: 2026-08-09  
Result: **failed (9/10 gates passed)**  
Evidence: `data/round-31-invariant-support.json`

## Experiment

Round 31 preserved the Round 28 model and dataset, Round 29 physical envelope,
and Round 30 quantity-specific source authority. It excluded coordinates whose
source-selection standard deviation was at most `1e-8`, then calibrated the
maximum standardized-distance threshold using source data only.

The only invariant coordinate was earliest contact onset. Removing it raised
the support threshold from Round 30's `3.5528` to a calibration-covered
`35.1271`, without using held-out data.

## Results

- Position remained authorized; learned velocity remained denied.
- Calibration dispatched position on 39/40 episodes (97.5% coverage).
- Held-out position dispatched on 210/330 episodes.
- Held-out wrapper position RMSE was `0.045542 m`, 43.8% below persistence
  (`0.080982 m`).
- Dispatched position RMSE was `0.023933 m`, versus `0.087287 m` persistence on
  exactly the same subset: a 72.6% improvement.
- Velocity equalled persistence exactly.
- All 60 catastrophic raw position cases were contained, with no implausible
  learned dispatch and exact fallback identity.
- Support AUROC was `0.5694`; it remains descriptive, not an accepted general
  error-ranking claim.

## Sole failed gate

The one calibration support fallback substituted persistence for a raw model
prediction. Although fallback coverage was within the frozen 5% limit, that
substitution raised aggregate calibration position RMSE from `0.013844 m` raw
to `0.018894 m` wrapped. The preregistered gate required no degradation, so the
round fails overall.

This exposes a key distinction: epistemic distance can identify unfamiliar
context without proving that a chosen fallback is more accurate. Abstention and
fallback selection are separate learning and validation problems.

## Next hypothesis

A subsequent preregistered round should treat fallback authority independently.
It must learn or validate, using source data only, whether persistence is
preferable when support rejects the model. Until then, support rejection alone
cannot be interpreted as evidence that persistence is the better estimate.

## Claim boundary

No Round 31 claim is accepted because one frozen gate failed. The results are
strong engineering evidence for invariant-aware quantity dispatch in this
simulation, but do not authorize robot actions, hardware use, safety, causal
identification, or cross-platform generalization.
