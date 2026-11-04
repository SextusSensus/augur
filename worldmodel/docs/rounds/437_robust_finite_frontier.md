# Round 437 result: finite ambiguity-aware risk frontier

## Result

PASS. ABI v101 constructs a deterministic nondominated frontier from one to sixteen
supplied ABI v99 robust candidate-risk contexts. Candidate order is canonicalized by
candidate identity, and every off-diagonal relation is produced by the sealed ABI v100
pairwise comparator.

For candidate \(i\), let \(A_i\) mean robust chance admissibility and let \(j\prec i\)
mean that \(j\) strictly dominates \(i\) in both expectation and CVaR interval order.
The returned frontier is exactly

\[
\mathcal F=\{i\mid A_i\land\nexists j:\ A_j\land j\prec i\}.
\]

This is a partial-order frontier, not a scalar ranking. Incomparable candidates are
preserved rather than resolved through an undeclared weighting rule.

## Verified gates

- singleton, total-order, partial-order, all-inadmissible, and mixed-admissibility sets;
- byte-identical certificates under multiple input permutations;
- exact agreement of every matrix entry with ABI v100;
- canonical candidate IDs, context identities, robust chance numerators, and named
  domination witnesses;
- atomic rejection of duplicates, mixed semantics, stale identities, invalid counts,
  nonzero hidden tails, malformed/nonfinite contexts, and rational overflow;
- deterministic C17 ABI v101, package 1.1.0 metadata, and 104/104 native tests.

## Claim boundary

The certificate describes nondominance within the supplied finite set. It neither
proves that the set contains every useful action nor chooses among incomparable
candidates. It establishes no empirical calibration, optimal-control, policy,
runtime, hardware, safety, or execution authority.

Evidence: `data/round-437-robust-finite-frontier.json`.

