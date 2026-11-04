# Round 202 - Signed External Result Ingestion

The verifier checks one Ed25519 operator signature over the complete result
manifest and three distinct auditor signatures over exact post-training audit
bytes. Three safe-JSON checkpoints, three seed metrics artifacts, and three
audit reports are role-complete, package-bound, and content-verified.

Changed payloads, changed manifests, missing seed results, incorrect audit roles,
and accepted run-ID replay fail closed. Checkpoint JSON is structurally inspected
for finite numeric state only and is never loaded or executed.

Successful ingestion creates a quarantined verified result. Signatures prove key
possession and content integrity, not the physical truth of signed measurements.
No promotion or runtime authority follows.
