# Round 169 Plan: External-Role Trust Attestation

Date: 2026-08-10  
Status: preregistered; implementation in progress  
Training calls permitted: 0

Verify a pinned Ed25519 root, its signature over a time-bounded signer policy,
and two provenance attestations from distinct authorized roles, keys, and
entities: independent auditor and facility quality officer. Every statement
must bind the exact provenance ID/hash, source kind, claims, issuance, and expiry.
Revoked, expired, substituted, duplicated-role, producer-role, or malformed
chains must fail before packaging.

The deterministic fixture tests cryptography and role separation in a test trust
domain. It remains analytical; trust-anchor governance, physical trials, and
physical cluster independence cannot become true in this round.
