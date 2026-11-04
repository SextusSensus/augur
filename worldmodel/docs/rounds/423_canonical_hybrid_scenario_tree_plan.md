# Round 423 preregistration: canonical hybrid scenario-tree layer

## Objective

Canonicalize logical ABI v67 bounded scenario trees over one to eight canonical ABI v86
branch-coverage nodes.

## Gates

1. encode tree provenance, counts/depth/horizon summaries, canonical topology tuples,
   sorted edge/leaf tables, and one ABI v86 digest per node;
2. derive deterministic parent-before-child order and prove sibling permutation identity;
3. bind every child and recompute root, parent, depth, event, edge ownership, continuity,
   uniqueness, and once-only edge accounting invariants;
4. reproduce valid two-level and reachable-abstention trees;
5. reject orphan, wrong-parent-edge, duplicate/pruned leaf, depth, horizon, summary,
   digest, child-order, malformed, count, and capacity failures atomically;
6. report parent, expanded-tree, and deduplicated-DAG sizes separately;
7. expose deterministic C17/package ABI v87 and pass the full dependency suite;
8. preserve no runtime, hardware, or execution authority.

## Claim boundary

Passing will extend portable composition through logical ABI v67 for bounded supplied
trees. It will not discover scenarios, prove probabilistic completeness, detect events,
control hardware, or authorize deployment.

## Outcome

Implemented and accepted. See `423_canonical_hybrid_scenario_tree.md` and the machine
receipt `data/round-423-canonical-hybrid-scenario-tree.json`.
