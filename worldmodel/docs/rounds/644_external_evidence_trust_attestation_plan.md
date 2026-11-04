# Round 644 External Evidence Trust and Attestation Plan

Status: frozen before implementation  
Date: 2026-08-19  
Predecessor: sealed Round 643  
Entry completion: 94.40%

## Scientific and product question

Can externally returned training, evaluation, simulator, and hardware evidence be
accepted through independently anchored identities, revocation-aware signatures,
environment attestations, and anti-fixture provenance without allowing repository
fixtures or self-asserted keys to become production evidence?

This round builds the trust and intake infrastructure. It cannot manufacture external
trust anchors, authentic executions, independent evaluators, simulator runs, robot
trials, safety approval, deployment approval, or physical authority.

## Frozen gates

1. Trust policy and external root-enrollment boundary.
2. Campaign-owner production-key activation request.
3. Independent evaluator-key activation request.
4. Hardware-operator and safety-approver key activation requests.
5. Remote execution-environment attestation intake.
6. Anti-fixture provenance and witness-chain verification.
7. Trusted external training-run evidence intake.
8. Trusted evaluation/simulator/hardware evidence intake.
9. Zero-code trusted evidence acceptance journey.
10. Packaging, predecessor preservation, and complete regression.

## Gate 1 acceptance bar

- Bind the exact Round 643 seal and freeze algorithms, roles, separation, quorum,
  expiration, revocation freshness, trust boundary, and zero authority.
- Require at least two distinct external root owners for future production activation.
- Repository fixtures and development keys may exercise verification mechanics but
  must remain explicitly non-production-trusted and unanchored.
- Unknown fields, seal substitution, role collapse, quorum reduction, stale or absent
  revocation policy, self-anchoring, malformed keys, fingerprint substitution,
  production-trust assertion, and physical-authority escalation fail closed.

## Claim boundary

An unanchored policy proves only that the trust requirements are complete and
machine-checkable. Production trust begins only when external roots satisfy the frozen
quorum and activation gates; repository-generated material never satisfies that fact.
