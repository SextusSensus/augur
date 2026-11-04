# Round 510: cross-cycle evidence non-reuse audit

## Result

**PASS — ABI v174, package 1.74.0.**

Round 510 binds the finite ABI v173 persistence trajectory to immutable acquisition
units and a presealed non-reuse policy. It separates evidence observations that must
be new from stable physical entities that may legitimately recur.

## Unit-level rule

For every cycle and novelty stratum, ABI v174 counts total, unique, newly acquired,
and replayed units. It independently exposes repeated sessions, endpoints, receipts,
source domains, and embodiment instances. The sealed fixture requires new unit,
session, endpoint, and receipt identities while allowing stable source-domain and
embodiment identities.

## Adversarial fixture

The fixture contains 16 rows and 15 unique immutable units. Composed novelty reuses
unit `10203` from cycle 3 in cycle 4, but changes its session, endpoint, receipt, and
certificate wrapper identities. ABI v174 still detects one replay and rejects the
composed stratum under the non-reuse policy.

Task, regime, and embodiment satisfy the policy and retain non-reuse-qualified
persistence. Composed novelty does not. A separate all-fresh control satisfies the
non-reuse policy for all four strata without converting Round 509's nonpersistent
composed trajectory into a persistent one.

## Refusal and abstention evidence

ABI v174 rejects row omission, duplication, noncanonical order, cycle substitution,
trajectory identity replacement, acquisition-manifest replacement, policy-semantic
relaxation, cycle-ID mismatch, invalid request fields, and output aliasing. The
predeclared unit count and policy-row semantic identity are bound independently from
their wrapper hashes. Unavailable lineage and insufficient certificate capacity are
distinct accepted abstentions. Evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 9/9 gates
- native regression: `177/177` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v174 header SHA-256:
  `D5EFE45E0DC6AF82157ADCD0369BFECDF94426293DB8C02DCD6627858F9B32DA`
- machine-readable record: `data/round-510-cross-cycle-evidence-nonreuse-audit.json`

## Claim boundary

This round proves only finite compliance with the exact sealed unit-identity reuse
policy. It does not prove statistical independence, unbiased sampling, training
causality, future persistence, generalization, safety, or execution readiness.

Project completion remains false.
