# Round 403: bounded hybrid scenario tree

## Result

**PASS.** ABI v67 composes up to eight ABI v66 branch-family nodes and 32 transition
edges into a depth-bounded scenario tree in which every supplied physical future is
accounted for exactly once as either a continued child or an explicit terminal leaf.

## Evidence

- the verified tree is `77 -> {88,99}` followed by `88 -> {111,122}`;
- all four ABI v64 edges and both ABI v66 families are independently replayed and
  byte-bound;
- the mode-88 child source certificate equals the root's mode-88 target certificate byte
  for byte;
- each non-root node names exactly one earlier parent and one parent transition;
- transition IDs `5002`, `5003`, and `5004` are explicit leaves, while `5001` is consumed
  exactly once by the child node;
- missing leaves, duplicate leaves, orphan parents, wrong parent edges, and reordered
  root evidence fail atomically;
- depth and total event horizon are explicitly bounded;
- an authentic abstaining reachable branch family propagates tree abstention;
- no branch probability, path choice, runtime activation, hardware approval, command
  delivery, or execution authority is produced;
- package 0.67 advertises ABI v67; native/C17 suite passes 70/70.

Implementation: `native/worldmodel_hybrid_scenario_tree.cpp`. Verifier:
`experiments/403_hybrid_scenario_tree_harness.py`. Machine receipt:
`data/round-403-hybrid-scenario-tree.json`.

## Representation and resource disclosure

ABI v67 stores evidence-bearing edges, not merely mode names: different reset receipts
that reach the same mode remain physically distinct. The fixed x64 certificate layout is
2,351,272 bytes in the focused verifier. Fixed allocation removes allocator and ownership
ambiguity, but this repeated nested evidence is too large for many embedded controllers.
It motivates content-addressed deduplication rather than pretending bounded means small.

## Claim boundary

This validates only a supplied finite tree. It does not discover unknown successors,
prove supplied branching complete globally, assign probabilities, select a path, merge
equivalent states, solve exponential tree growth, handle unbounded or Zeno executions,
approve hardware, deliver commands, or authorize execution.

