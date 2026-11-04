# Round 422 ABI v66 witness-sufficiency audit

## Result

**SUFFICIENT.** Logical ABI v66 retains every active ABI v64 transition certificate,
guard ID and closed interval, transition and target-mode identities, declared domain,
covered frontier, coverage class, overlap-pair count, event/source/common identities,
and full provenance.

These witnesses are sufficient to recompute domain-relative interval coverage, positive-
width overlap count, duplicate guard/transition/target rejection, common-source equality,
component abstention propagation, and the final valid/abstained state.

## Canonical ordering requirement

Logical ABI v66 preserves input branch order, even though coverage classification is
order-independent. Canonical ABI v86 must impose one total branch order—lexicographically
by `(guard_lower_bits, guard_upper_bits, guard_id, transition_id)`—before encoding. Its
resolver must accept children in that canonical order and reconstruct the canonicalized
logical receipt. Permuted equivalent branch sets must therefore share canonical bytes,
while the original native fixed-layout byte sequence need not.

No logical ABI v66 witness correction is required.

