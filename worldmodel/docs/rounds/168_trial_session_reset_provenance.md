# Round 168: Trial, Session, and Reset Provenance

Date: 2026-08-10  
Decision: accepted structural infrastructure, 9/9 gates  
Training calls: 0

## Contract and evidence

Each of 18 future-test causal groups maps exactly once to a unique trial, reset
event, and raw log. Trials also bind environment snapshots, UTC intervals, and
sessions. Collection metadata binds device, firmware, protocol, pseudonymous
operator, calibration, clock, facility, source kind, and attestation.

All 57 evidence files are checksum-verified and copied into a portable package;
with `provenance.json`, 58 artifacts verify. Source deletion, relocation, and a
second materialization remain byte-identical under provenance ID
`87562a28e3312bb2`.

The CLI rejects missing trials, duplicate resets, overlapping session trials,
expired calibration, modified evidence, path escape, lineage substitution,
package tampering, overwrite, and a fully rehashed internal reset-reference
substitution. Operators use JSON plus `provenance.py create` and `inspect`; no
source or mathematical changes are required.

## Authority boundary

The fixture is analytical and self-attested. Structural provenance is complete,
but physical trials declared, external attestation, physical cluster
independence, and hardware approval all remain false. Unique IDs and hashes prove
consistency, not truthful physical resets or stochastic independence.

Round 169 should add external trust roots, signature verification, signer-role
separation, revocation, and expiry without permitting self-promotion of authority.
