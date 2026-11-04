# Round 580 fit-execution envelope: sealed progress

Status: sealed on 2026-08-17

## Result

The infrastructure now prepares a deterministic, content-addressed fit request for an exact compiled job, conformant backend binding, and actively leased worker. The published payload contains exactly four `train` rows. The two validation, two calibration, and two test rows are represented only by count and SHA-256 commitments; none of their row bytes are exposed to fitting.

The independent inspector rehashes every artifact and rejects a non-train row in the fit payload. Equivalent relocated runs produce envelope `2058c9fcf010a7d7`. Nine wrong-lineage, dataset, owner, tick, lease, path, and output controls plus an artifact tamper control fail closed.

## Verification

- `python experiments/580_fit_execution_envelope_harness.py`: pass.
- Rounds 577-579 regression harnesses: pass.
- `python scripts/validate_research_to_product_progress.py`: pass.

The sealed package is `packages/round-580-fit-envelope`; its manifest SHA-256 is `eb594d9e7a602ed3a377933706d02769614791b272e62d6a0e8458b18b126ff3`.

## Percentage decision

- Verification/governance: 70% -> 72% (+0.14 weighted).
- No-code training pipeline: 50% -> 56% (+0.18 weighted).
- Product onboarding: 40% -> 43% (+0.06 weighted).
- Overall: 53.36% -> **53.74%** (public shorthand 54%).
- Actual training and learned validation remains **2%**; backend and training calls are zero.

## Claim boundary

This is fit-input preparation, not model fitting. The backend declares execution unavailable, so the envelope is not dispatchable. No learned weights, checkpoints, performance, evaluation, calibration, simulation, hardware, safety, or deployment authority is claimed.
