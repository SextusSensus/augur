# Round 162: Sealed Future-Test Lifecycle

Date: 2026-08-10  
Decision: accepted, 9/9 gates  
Training calls: 0

## Research question

Can a downstream user prepare learning infrastructure while a nonempty future
test remains split-audited, identity-bound, and byte-inaccessible to the
readiness project?

Round 162 separates learning readiness from evaluation custody.

## Source roles

The combined source contains:

| Role | Records | Programs |
|---|---:|---:|
| observational fit | 126 | 14 |
| on-policy fit | 126 | 14 |
| calibration | 126 | 14 |
| future test | 126 | 14 |
| **total** | **504** | **56** |

Before sealing, all 56 programs pass the continuity, causal-group, exact-content,
and resolution-grounded split audits. The combined audit evaluates 588 cross-
role same-mechanism program pairs.

## Reservation boundary

`evaluation.py reserve` emits only:

- test SHA-256, byte count, and record count;
- the three learning-role artifact hashes;
- source manifest and policy lineage;
- split-audit summary; and
- an immutable status object.

It does not copy the test artifact. The reservation status is:

```text
sealed=true
opened=false
test_bytes_present=false
training_access_allowed=false
evaluated=false
simulation_eligible=false
hardware_approved=false
```

Readiness project schema 1.1 optionally binds this reservation as a fifth
top-level input. The learning manifest still has `test=0`, and its three leaf
hashes must exactly match the reservation. The readiness package records test
identity and count but contains no test bytes.

## Explicit opening

`evaluation.py open-evaluation-only` requires both the reservation directory
and the separately held test file. It verifies SHA-256 and byte count before
copying the file into a different output directory. Opening status explicitly
sets:

```text
evaluation_only=true
training_access_allowed=false
training_started=false
evaluated=false
simulation_eligible=false
hardware_approved=false
```

Opening does not mutate or upgrade readiness status. It does not execute a
model or compute a metric.

## Evidence

- reservation ID: `1fcf91825fceee9e`;
- readiness ID: `d9ce3061e2a45b25`;
- evaluation opening ID: `ddbffa4b911a0e92`;
- reservation files: `2`; test-byte files: `0`;
- reserved/opened test records: `126/126`;
- reservation and opening reproduction: byte-identical;
- wrong test file and overwrite: rejected;
- substituted learning hash and pre-opened reservation: rejected;
- renamed half-resolution test leakage: rejected before reservation;
- training-capable commands: `0`.

## Boundary and next proof

Accepted claim: a nonempty analytical future test is split-audited and identity-
bound while its bytes remain outside readiness until a separate evaluation-only
opening action.

Not accepted: cryptographic encryption, independent third-party escrow,
evaluation metrics, trained-model performance, independently collected robot
data, simulation eligibility, or hardware approval.

Round 163 should define a prediction-submission contract and a metric-only
evaluation runner. It should accept externally generated predictions, bind them
to one opening and candidate identity, compute dimensioned state/contact/impulse
metrics without any fitting code, and keep evaluation results separate from
training, deployment, and safety authority.
