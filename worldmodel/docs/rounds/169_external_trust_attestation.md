# Round 169: External-Role Cryptographic Provenance Attestation

Date: 2026-08-10  
Decision: accepted test-domain trust infrastructure, 9/9 gates  
Training calls: 0

## Verified chain

An out-of-band SHA-256 pin anchors an Ed25519 root. The root signs a bounded
signer policy requiring two roles: independent auditor and facility quality
officer. Their keys and entities must differ. Each detached signature binds the
exact provenance ID/hash, analytical source kind, frozen claims, key, role,
entity, issuance, and expiry.

The verifier enforces root pinning, root policy signature, policy validity,
signer authorization, expiry, revocation, exact claims, and distinct roles,
keys, and entities. The portable 64-artifact package reproduces byte-identically
under attestation ID `0916f330b1c5318c` and provenance ID `87562a28e3312bb2`.

Expired attestations, revoked keys, provenance-hash substitution, root
substitution against the external pin, duplicate role/entity signers, packaged
attestation tampering, and overwrite are rejected.

## Authority boundary

The following become true in the deterministic test domain:

```text
cryptographic_chain_verified=true
required_signer_roles_verified=true
external_role_attestation_verified=true
```

The following remain false:

```text
trust_anchor_governance_verified=false
physical_trials_attested=false
physical_cluster_independence_verified=false
hardware_approved=false
```

Signatures authenticate keys and bytes, not the truth of claims. Round 170
should compose provenance, attestation, bounded evaluation, and source-kind
requirements into one authority certificate that refuses promotion whenever
any premise remains false.
