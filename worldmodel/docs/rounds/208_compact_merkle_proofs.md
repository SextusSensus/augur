# Round 208: Compact Merkle Inclusion and Consistency Proofs

Result: **PASS**, 12/12 gates.

Domain-separated Merkle Mountain Range heads for Round 207 sizes 2 and 3 bind
the exact signed publication receipts. Every current entry verifies using a
compact peak/path proof, and the size-2 frontier plus one appended leaf verifies
the size-3 root without the snapshots.

Leaf, index, path hash, path side, size, root, frontier, append, receipt binding,
and signature attacks fail. An exhaustive property sweep verifies every index
and next append for sizes 1–128: 8,384 checks. At sizes 1,023 and 1,024,
inclusion uses 16 and 10 hashes; the size-1,023 append frontier uses 10 hashes.

This is a custom versioned MMR, not RFC 6962. Only one-entry consistency is
implemented. The protocol assumes SHA-256 collision resistance and does not
prove service availability, data truth, physical validity, activation, or
deployment authority.
