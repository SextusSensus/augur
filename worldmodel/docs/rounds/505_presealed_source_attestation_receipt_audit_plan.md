# Round 505 preregistration: presealed source-attestation receipt audit

## Objective

Bind every ABI v168 source-attestation identity to an independently verified issuer
receipt. This upgrades source lineage from unauthenticated labels to claims verified
relative to an explicit trust registry, without pretending that issuer trust proves
physical truth or statistical independence.

## Scientific object

For every endpoint source tuple `S_i`, require a receipt `A_i` containing

```text
(receipt_id, issuer_id, subject_source_tuple_hash, verification_method,
 verification_time, validity_interval, verifier_id, verification_result).
```

The receipt subject must equal the canonical content identity of the complete ABI
v168 lineage row. Its issuer and verifier must occur in a presealed trust registry,
and the verification time must lie inside the receipt validity interval. Receipt
IDs and subject bindings must be unique.

The audit verifies certificate composition and registry-relative trust. Signature
verification is performed by the named upstream verifier and must be represented by
a content-bound verification certificate; ABI v169 will not silently invent or
substitute cryptographic verification.

## Required ABI resolution

ABI v169 will consume complete ABI v168 evidence, the original source-lineage
manifest, a sealed issuer/verifier trust registry, a receipt manifest, and one
verification certificate/summary per receipt. Every object, role, method, time,
identity, provenance value, and seal is content-bound.

## Preregistered gates

1. bind every ABI v168 lineage row to exactly one receipt subject;
2. require unique receipt, issuer, verifier, and verification-certificate lineage;
3. require issuer and verifier membership in the sealed trust registry;
4. require exact subject-source-row content identity equality;
5. require successful, complete, nonexpired upstream verification evidence;
6. preserve failed or unavailable receipt verification without deleting endpoints;
7. expose per-stratum authenticated and unauthenticated source counts;
8. reject omission, duplication, subject substitution, untrusted issuers/verifiers,
   stale receipts, post-seal edits, hidden rows, and output aliases;
9. distinguish unavailable verification evidence from certificate capacity and
   prove deterministic output;
10. deny objective physical truth, stochastic independence, source
    representativeness, arbitrary-environment generalization, safety, and execution.

## Planned fixtures

Bind all sixteen Round 504 lineage rows. Use trusted, valid receipts for task and
regime novelty, and include one expired receipt plus one untrusted issuer in the
embodiment/composed evidence. Preserve exact failure positions. Test receipt replay,
subject swapping, verifier substitution, registry editing, and validity-boundary
semantics.

## Claim boundary

Passing will prove authentication only relative to the sealed registry and upstream
verification certificates. It will not prove that an issuer is honest, that logged
events occurred in physical reality, that samples are independent, or that evidence
represents deployment conditions.
