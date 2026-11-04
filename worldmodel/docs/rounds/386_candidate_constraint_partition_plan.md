# Round 386 preregistration: candidate constraint partition

## Objective

Partition a finite set of candidate action IDs by their ABI v49 conjunction outcomes,
without ranking, selecting, or executing any candidate.

## Classes

1. robustly admissible: conjunction definitely satisfied;
2. definitely rejected: conjunction definitely violated;
3. unresolved: indeterminate or no decision.

Exact and geometric-only admissible candidates remain separate sub-classes. A
geometric-only satisfied candidate is geometrically admissible, not exact-semantic
admissible.

## Gates

1. all three primary classes and both admissible source sub-classes;
2. every candidate appears in exactly one class;
3. duplicate candidate IDs or mixed evidence fail atomically;
4. indeterminate and missing evidence are never admitted;
5. definite violations are never unresolved;
6. candidate storage permutation yields canonical sorted partitions;
7. state/action identity, constraint receipt, provenance, and evidence bind;
8. empty candidate sets, capacity, invalid outcome, certificate, and alias failures are
   atomic;
9. output exposes no selected action and grants no execution authority;
10. deterministic fixed allocation, package/C17 surface, and timing disclosure.

## Claim boundary

Passing establishes evidence-preserving candidate partitioning only. It does not optimize,
select, command hardware, prove liveness, or guarantee task success.

