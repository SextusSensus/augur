# Round 422: canonical hybrid branch-coverage layer

## Result

**PASS.** Canonical ABI v86 serializes logical ABI v66 branch families over ordered ABI
v84 transition digests and completes the declared logical ABI v50-v66 portability chain.

## Representation and verification

The variable `WMHB` schema-1 record has a 192-byte base plus 48 bytes per active branch.
Branches are sorted by `(guard_lower_bits, guard_upper_bits, guard_id, transition_id)`.
Each tuple retains guard/transition/target identity, closed interval, and ABI v84 digest.

The resolver binds children in canonical order, checks common source evidence and event
identities, rejects duplicate guard/transition/target identities, recomputes domain-
relative positive-width overlaps and the closed-interval coverage frontier, verifies the
reported class/frontier/count, propagates component abstention, and reconstructs the
canonicalized fixed-layout logical receipt.

## Evidence

- disjoint, overlapping, uncovered, permuted, and component-abstaining families resolve;
- equivalent native branch permutations produce identical canonical bytes;
- derived coverage summary, transition/target identity, guard interval, and digest
  inconsistencies reject;
- malformed framing, swapped children, and insufficient capacity reject atomically;
- the two-branch parent is 288 bytes; its expanded two-transition tree is 16,080 bytes;
- package 0.86 exposes ABI v86; the strict native/C17 suite passes 89/89.

Verifier: `experiments/422_canonical_hybrid_branch_coverage_harness.py`. Receipt:
`data/round-422-canonical-hybrid-branch-coverage.json`.

## Portability milestone

Canonical ABIs v70-v86 now continuously cover logical ABIs v50-v66. ABI v70 is the
self-contained root and decodes directly; ABIs v71-v86 bind typed child digests and
resolve their embedded logical certificates. Every layer has a passing round receipt,
package metadata, C/C++ source/header surface, and dependency-suite evidence.

This milestone is representation portability, not overall project completion. It does
not make the model trained, establish broad physical-world intelligence, certify hardware
safety, or authorize execution.

