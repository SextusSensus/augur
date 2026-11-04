# Round 580 fit-execution envelope: plan

Status: preregistered

## Product gap

The system can compile jobs, manage resumable leases, and bind a backend, but it does
not yet create the least-privilege request that an owning worker may give to a fit
backend. Passing an entire dataset would expose validation, calibration, and test
examples to fitting and invalidate later scientific claims.

## Objective

Prepare an immutable fit-only envelope binding the exact job, backend, live worker
lease, recipe, dataset bytes, and request tick. Materialize only `train` rows. Retain
hash commitments—but no row content—for validation, calibration, and test partitions.

## Preregistered gates

- Verify complete job and backend-binding manifests and their cross-lineage.
- Require a running worker lease owned by the requesting worker, for the same job,
  at a strictly increasing unexpired tick.
- Verify dataset bytes and every structured row against the compiled recipe.
- Export only `train` rows to the fit payload; withhold all other role bytes.
- Bind fit bytes, withheld-role commitments, lease, worker, recipe, and authority in
  a deterministic envelope ID and atomic artifact manifest.
- Inspect the package independently and reject hash tampering or withheld-role leakage.
- Reject wrong lineage, owner, tick, lease, dataset, row structure, unsafe/existing
  output, and malformed or altered artifacts.
- Do not invoke a backend, optimizer, model fit, evaluation, or deployment operation.

## Claim boundary

Passing proves preparation and role isolation only. It does not prove backend
execution, useful learning, checkpoint validity, generalization, calibration,
simulation eligibility, hardware safety, or deployment readiness.
