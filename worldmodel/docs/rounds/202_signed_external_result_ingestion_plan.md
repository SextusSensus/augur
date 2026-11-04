# Round 202 - Signed External Result Ingestion Plan

## Cryptographic identities

Use Ed25519 signatures. A frozen trust registry binds entity IDs, roles, key IDs,
and 32-byte public keys. The external training operator signs the canonical
complete result manifest. Three distinct auditors separately sign the exact
bytes of the sealed-integration, interface/forgetting, and rollback reports.

## Content and lineage

The manifest must bind the Round 201 package, authorization, dry run, operator,
all three frozen seeds, safe JSON checkpoints, per-seed metrics, and the three
mandatory audit artifacts by SHA-256 and byte length. The run ID is content
derived. Every artifact is supplied by role and rehashed; filenames and operator
claims are not trusted.

Checkpoint JSON must contain only a declared schema, package ID, seed, and finite
numeric state dictionary. Metrics and audit JSON have exact schemas. Every audit
must be accepted, package-bound, and signed by the correct independent role.

## Replay and authority

Previously accepted run IDs are refused. Successful ingestion produces a
quarantined verified-result record. It does not deserialize executable objects,
load a checkpoint into runtime, promote a model, activate commands, grant
simulation eligibility, or approve hardware.
