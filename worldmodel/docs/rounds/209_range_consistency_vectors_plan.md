# Round 209 Plan: Multi-Entry Range Consistency and Test Vectors

## Claim

For an old custom-MMR tree of size `n` and an appended ordered range of `k >= 1`
entries, the proof contains the old binary frontier plus the `k` appended entry
hashes. Verification reconstructs the old root, incrementally merges the range,
and compares the new root. Proof hash count is

`popcount(n) + k <= floor(log2(n)) + 1 + k`,

so complexity is `O(log n + k)`. It is not claimed to be `O(log n)` independent
of an unseen appended range.

## Independence controls

A slow recursive reference implementation must share no tree-building helpers
with the production module. Fixed versioned vectors contain literal entry hashes
and expected roots. Production and reference roots must match every vector and
an exhaustive matrix of old sizes and appended-range lengths.

## Gates

Accept ranges crossing no carry, one carry, and multiple binary-frontier carries.
Reject reordered, missing, extra, altered, empty, wrong-size, wrong-frontier,
wrong-old-root, and wrong-new-root proofs. Preserve Round 208 one-append results
and all nongranting boundaries.

## Boundary

Vectors standardize this repository's custom MMR version only; they are not an
external standard or independent third-party implementation. SHA-256 assumptions,
availability, physical truth, activation, and deployment authority remain open.
