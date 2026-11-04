# Round 505: presealed source-attestation receipt audit

## Result

**PASS — ABI v169, package 1.69.0.**

Round 505 binds each ABI v168 source-lineage row to a receipt payload, a sealed
issuer/verifier registry, and unique external verification certificate and summary
identities. Authentication is explicitly relative to that registry and verification
evidence.

## Trust-relative object

A source endpoint is authenticated only when all of the following hold:

```text
receipt subject == canonical source-lineage-row identity
issuer is registered, active, current, and trusted
verifier is registered, active, current, and trusted
receipt and verification times lie inside the validity interval
external verification certificate is complete and positive
```

The receipt payload identity excludes its certificate-link fields, avoiding a
content-addressing cycle; the enclosing sealed manifest separately binds the exact
certificate and summary identities.

## Sealed fixture

Fourteen of sixteen endpoints authenticated. Endpoint `8` carried a correctly
preserved expired receipt. Endpoint `15` used a registered but explicitly untrusted
issuer. Their novelty-stratum authentication totals were:

```text
task-only:       4/4
regime-only:     4/4
embodiment-only: 3/4
composed-all:    3/4
```

The family result is valid-negative and failure indices `[8, 15]` remain present.

## Refusal evidence

ABI v169 rejects subject swapping, receipt replay, unknown issuer or verifier IDs,
registry edits, certificate edits, binding substitution, receipt omission, source
manifest edits, nonzero reserved fields, and output aliasing. Verification
unavailability and output-capacity insufficiency are distinct accepted abstentions.
Repeated evaluation is byte deterministic.

## Verification evidence

- focused verifier: `PASS`, 8/8 gates
- native regression: `172/172` tests passed
- installed-package consumer: configured, linked, loaded, and ran successfully
- source/installed ABI v169 header SHA-256:
  `C8104DC78064D2E227386634F006AFA1403404220EF74E0660EF49AE44CC68F7`
- machine-readable record:
  `data/round-505-presealed-source-attestation-receipt-audit.json`

## Claim boundary

This round proves authentication only relative to the sealed registry and named
external verification certificates. It does not prove issuer honesty, objective
physical truth, stochastic independence, source representativeness, arbitrary-
environment generalization, safety, or execution authority.

Project completion remains false.
