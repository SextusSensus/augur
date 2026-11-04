# Round 592 plan: portable observed attachment memory ABI

Status: preregistered before implementation

## Objective

Port the Round 591 observed-only attachment transaction into public C ABI v237 so a
robotics or virtual-experience integrator can carry caller-owned relation memory
across processes and languages without adopting Python.

## Contract

The call receives an immutable prior memory snapshot, force-aware proposal, later
observation, supplied reconciliation, expected content identities, and exact base
revision. It independently reconstructs the reconciliation disposition. A valid
observed support/attachment result returns a new memory snapshot and chained event
receipt. Quarantine returns a successful non-mutating receipt whose output memory is
byte-identical to the input. Invalid, stale, duplicate, aliased, or tampered calls
leave caller outputs untouched.

## Acceptance gates

1. Public C17 layout consumer reports ABI v237.
2. Justified attachment commits exactly once at revision + 1.
3. Missed close commits observed support and retry intent.
4. Rejected close commits observed support without retry.
5. Unjustified attachment is quarantined without revision or byte changes.
6. Proposal/observation/reconciliation content identities and causal lineage bind.
7. Stale revision, duplicate reconciliation, tamper, non-increasing tick, wrong
   entity/action/relation, reserved fields, and pointer aliasing fail atomically.
8. Deterministic replay and caller-input immutability pass.
9. Focused native and installed-package consumers pass under strict compilation.
10. Prediction, execution, safety, hardware, deployment, perception, image/video,
    and world-generation authority remain false.

## Claim boundary

This round proves a portable, stateless, in-process observed-relation transaction.
It does not prove distributed consensus, crash-durable storage, authenticated sensor
origin, force-closure computation inside C ABI v237, realtime safety, hardware, or
deployment readiness.
