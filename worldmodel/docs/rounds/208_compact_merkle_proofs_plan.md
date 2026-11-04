# Round 208 Plan: Compact Merkle Inclusion and Consistency Proofs

## Construction

Entry hashes become leaves with domain separation
`L(x) = SHA256(0x00 || bytes(x))`; internal nodes use
`N(a,b) = SHA256(0x01 || a || b)`. The ordered leaves are partitioned into
left-to-right perfect binary peaks according to the binary expansion of tree
size. Peaks are bagged left to right with `N` to obtain the published root.

An inclusion proof contains the perfect-tree authentication path inside the
target peak and the other peak roots. A one-entry consistency proof contains the
old peak frontier and appended entry hash. Both have `O(log n)` hashes; no full
snapshot is required by the verifier.

## Gates

Bind signed size-2 and size-3 tree heads to the exact Round 207 receipt hashes.
Verify inclusion of every current entry and the one-entry extension. Reject leaf,
path, side, index, size, root, frontier, append, receipt-binding, and signature
tampering. On 1,023 and 1,024 synthetic leaves, enforce the preregistered
logarithmic hash-count bound.

## Boundary

This is a custom, versioned Merkle Mountain Range contract, not RFC 6962
interoperability or a deployed transparency service. Cryptographic hashes do not
prove data truth, physical validity, availability, activation, or deployment
authority.
