# Round 203 - Rooted Trust, Expiration, and Revocation

A pinned Ed25519 fixture root signs four unique role certificates and a fresh,
monotone CRL. Resolution verifies issuer binding, signatures, exact evaluation-
time validity, uniqueness, revocation absence, CRL freshness, and sequence floor
before producing the registry consumed by Round 202 ingestion.

Revoked, expired, future, forged, wrong-root, stale-CRL, and rolled-back-CRL
states fail closed. The valid derived registry still produces only a quarantined
verified result with no checkpoint loading or authority.

Root and leaf keys are deterministic fixtures. Production custody, identity
proofing, trusted time, and revocation delivery remain outside this result.
