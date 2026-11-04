# Round 430 preregistration: finite conservative risk frontier

## Objective

Lift ABI v93's pairwise partial relation to a bounded finite candidate set without
inventing a total order or selecting an action. The output is an auditable frontier of
non-dominated, chance-admissible candidate identities.

## Proposed semantics

Given \(N\) candidate bundles under one shared comparison context:

1. validate every ABI v92 -> v91 -> v90 chain before writing output;
2. evaluate exact chance admissibility for every candidate;
3. compare every admissible unordered pair with the ABI v93 strict two-criterion rule;
4. exclude a candidate from the frontier only when at least one admissible candidate is
   proven to dominate it;
5. retain all candidates involved only in equality, overlap, or crossed comparisons;
6. expose the complete comparison matrix and domination witnesses, not merely a winner.

## Preregistered gates

1. reproduce singleton, all-indeterminate, one-dominator, multiple-frontier, and
   all-inadmissible sets;
2. prove permutation invariance of the frontier and pairwise matrix after identity-based
   canonicalization;
3. prove every excluded admissible candidate has a named strict-dominance witness;
4. reject duplicates, mixed semantics/confidence/body/action-space/clock, stale parent
   chains, excess capacity, and arithmetic overflow atomically;
5. preserve all indeterminate candidates rather than resolving ties heuristically;
6. expose deterministic C17 ABI v94 while retaining no policy, runtime, hardware,
   safety, action-selection, or execution authority.

## Claim boundary

Passing will establish finite conservative Pareto-frontier construction over supplied
risk certificates. It will not establish empirical calibration, optimal control,
closed-loop safety, or permission to execute any candidate.
