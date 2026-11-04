# Round 437 preregistration: finite ambiguity-aware risk frontier

## Objective

Lift ABI v100's pairwise relation to a caller-supplied finite set of distinct ABI v99
robust candidate-risk contexts. Return the exact nondominated set under one shared
chance constraint. Do not select an action when multiple candidates remain.

Candidate \(i\) belongs to the frontier iff it is robustly chance-admissible and no
other admissible candidate strictly dominates it under ABI v100's expectation and
CVaR interval rule.

## Preregistered gates

1. reproduce singleton, total-order, partial-order, all-inadmissible, and mixed
   admissibility frontiers;
2. prove permutation invariance and pairwise consistency with ABI v100;
3. preserve exact context identities and deterministic canonical frontier ordering;
4. reject duplicates, mixed shared semantics, stale identities, invalid counts,
   nonfinite contexts, and exact-rational overflow atomically;
5. expose C17 ABI v101 and package metadata with bounded caller-owned storage;
6. retain no selection, policy, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing will establish finite-set nondominance bookkeeping over supplied robust
contexts. It will not establish empirical calibration, candidate completeness,
optimal control, policy quality, hardware safety, or deployment authority.
