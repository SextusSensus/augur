# Round 122: Friction Control Failure Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 8/8 gates passed**  
Evidence: `data/round-122-friction-control-failure-audit.json`

Round 122 performed no training or simulation. It exactly paired and stratified
all 1,536 calibrated-versus-fixed Round 121 episodes. Aggregate costs reconcile
to the parent evidence and the analysis reproduces in a fresh process.

Across the combined held-out-friction populations, calibrated cost is `7.96%`
lower than its source cost; the old fixed policy improves by `56.70%`. The
largest joint failure is the zero-displacement goal: calibrated cost is
`0.16135` versus fixed `0.00297`. Calibrated wins exhibit more, not fewer,
program switches than losses, so simple switching suppression is not supported.

The diagnostic prioritizes a matched same-model commitment experiment. The
Round 121 fixed comparator uses the older local predictor, so its advantage
cannot yet be attributed causally to commitment rather than its model.
