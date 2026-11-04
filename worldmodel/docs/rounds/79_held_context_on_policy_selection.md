# Round 79: Held-Context On-Policy Selection

Date: 2026-08-09  
Result: **rejected (5/10 gates passed)**  
Evidence: `data/round-79-held-context-on-policy-selection.json`

## Robust selection audit

Five folds each fit on four calibration contexts and evaluate iterations 0-3
on the untouched fifth context. Every update regenerates exactly 1,596 fit-
context states from its current policy. Held targets never enter fitting, and
external contexts are not read during selection.

No iteration count is feasible across all folds:

| Iteration | Worst held closed ratio | Mean held closed ratio | Worst teacher RMSE degradation | Feasible |
|---:|---:|---:|---:|---|
| 0 | 6.1061 | 1.1529 | 0.00% | no |
| 1 | 5.9933 | 1.2095 | 544.78% | no |
| 2 | 5.5390 | 1.1348 | 638.19% | no |
| 3 | 10.3993 | 1.4455 | 637.83% | no |

Iteration 0 is selected as the deterministic diagnostic rollback because no
feasible count exists. Consequently, all-source replay performs zero updates
and the final checkpoint is exactly the Round 75 model.

## Final audit

Teacher preservation and support pass exactly. Closed results reproduce Round
76: depth-2 position improvement is -51.48% calibration and -53.97% unseen;
velocity is -4.63% and 6.68%; impulse and contact also miss authority gates.
Calibration first-action agreement remains 50.00%, and maximum error growth is
`3.90x`.

## Scientific interpretation

Round 78's all-source gains do not survive mechanism-held validation. More
importantly, the teacher-only fold models cannot meet the absolute authority
bars on every held physical context even before on-policy updates. This is not
only an iteration-stopping problem: the existing data and fixed head family do
not identify transferable physical mechanisms from four contexts.

The next representation should infer an episode-level physical latent from
observable transition history—without receiving friction labels—and should be
evaluated under the same held-context protocol. Additional source contexts may
also be required before claiming robust system identification.

## Claim boundary

No robust update, closed rollout, or learned planning authority is accepted.
Round 75 remains the teacher-forced checkpoint. No policy, hardware, safety,
broad robotics, or deployment claim follows.

## Identities

- checkpoint file SHA-256: `1be74f4fd2c0987e4f515a750b42879eb29ccb47286a2cb3384156f0cefdd5ae`;
- core SHA-256: `cdf0d2ccac187ce8d31c7cc16e9c033a715112f8cb11b491d589bd1e0a201b9d`;
- evidence SHA-256: `2e14a3fb56b3a163f6f8792ce5d54e71983f7a9a50e17c80ec59c93dcae5a0f0`.

## Next falsifiable step

Preregister observable episode-level system identification. Infer a compact
physical latent from prior action/state/contact/impulse history, never from a
friction or context label. Test latent identifiability and transition gains in
leave-one-source-context-out folds before any external evaluation.
