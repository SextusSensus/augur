# Round 203 - Rooted Trust, Expiration, and Revocation Plan

## Trust root and certificates

Pin one Ed25519 root descriptor by root ID, key ID, and 32-byte public key. The
root signs canonical signer certificates containing unique serial number,
entity, role, signing key, issuer binding, and integer UTC validity interval
`[valid_from, valid_until)`. A certificate is usable only when its signature is
valid and the evaluation time lies inside that interval.

## Revocation list

The root separately signs a canonical certificate-revocation list (CRL) with a
monotone sequence number, issue time, exclusive next-update time, and revoked
serials with reason and revocation time. Resolution requires a fresh CRL and a
sequence no smaller than the verifier's frozen minimum, preventing trust-state
rollback.

## Composition

Resolve the Round 202 operator and three audit roles from valid, non-revoked
certificates, then pass only that derived registry into signed-result ingestion.
Certificate filenames or caller-supplied roles are never trusted.

## Falsification and boundary

Reject revoked, expired, not-yet-valid, forged, duplicate, wrong-issuer, stale-
CRL, and sequence-rollback states. Fixture root and leaf private keys remain
deterministically derived test secrets. This proves protocol mechanics, not
production hardware-backed custody, organizational identity, or physical truth.
