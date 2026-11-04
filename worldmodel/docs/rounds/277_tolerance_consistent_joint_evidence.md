# Round 277 - Tolerance-consistent joint evidence

Date: 2026-08-11

## Result

FAIL, 9/10 gates.

The exact-zero Round 276 evidence defect is repaired: `8.80e-32` negative
dissipation is safely below the preregistered `2e-7` tolerance, and every recorded
and fresh mechanics certificate passes. However, only 99/100 fresh graphs certify;
one single-contact graph safely abstains, violating the all-100 gate.

## Evidence

- Round 276 remains historical `FAIL`, 9/10.
- Recorded certified / abstained: `498 / 2`.
- Fresh certified / presented: `99 / 100`.
- Fresh joint residual: `3.84e-15`.
- Fresh penetration / positive energy: `3.47e-17 / 0`.
- Fresh energy identity: `2.58e-14`.
- Fresh negative dissipation: `0`.
- Solver/evidence hashes recorded.

## Abstention diagnosis

Fresh case 91 has one highly off-center contact. Increasing nonlinear evaluations
and relaxing the certificate through `1e-3` still produces no admissible solution;
at tolerance `0.1`, the best returned candidate retains `5.77e-3` joint residual.
This is compatible with rigid-friction Painleve inconsistency, not evidence that
an uncertified state should be returned. A new round must distinguish certified
solutions from explicit paradox abstention and independently audit the one-contact
regimes.

Artifacts:

- `experiments/277_tolerance_consistent_joint_evidence_harness.py`
- `data/round-277-tolerance-consistent-joint-evidence.json`
- `docs/rounds/277_tolerance_consistent_joint_evidence_plan.md`

