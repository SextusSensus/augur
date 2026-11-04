# Round 423: canonical hybrid scenario-tree layer

## Result

**PASS.** Canonical ABI v87 serializes and reconstructs logical ABI v67 bounded hybrid
scenario trees over canonical ABI v86 branch-coverage digests. This extends the declared
portable representation chain continuously through logical ABI v67.

## Representation

The variable `WMHT` schema-1 record is

\[
160 + 40N + 8E + 8L\quad\text{bytes},
\]

for node, edge, and leaf counts \(N,E,L\). Nodes are ordered root-first and then by
`(depth, parent_node_id, parent_transition_id, node_id)`. Every node stores its topology
tuple and canonical ABI v86 digest. Edge and leaf transition tables are independently
sorted. The tested two-node, four-edge, three-leaf record is 296 bytes; the maximum
bounded record is 992 bytes.

## Verification

Resolution binds children in canonical order and recomputes node uniqueness, root and
parent existence, depth increments, strict event-time progression, target-to-source
physical continuity, common clock/embodiment/candidate/action-space identities, edge
ownership, leaf membership, exactly-once edge accounting, observed depth, event horizon,
and valid/abstaining state propagation.

The focused verifier proves:

- byte-exact reconstruction for valid and reachable-abstaining trees;
- canonical topology, edge, and leaf ordering;
- binding of ordered ABI v86 child digests;
- rejection of topology, summary, digest, malformed-frame, swapped-child, and capacity
  failures without partial output;
- package ABI v87 metadata and C17 layout interoperability;
- the full native dependency suite passes 90/90.

Verifier: `experiments/423_canonical_hybrid_scenario_tree_harness.py`. Receipt:
`data/round-423-canonical-hybrid-scenario-tree.json`.

## Claim boundary

This is deterministic portability for supplied bounded trees. It does not discover
scenarios, estimate branch probabilities, prove probabilistic completeness, activate a
runtime, certify hardware safety, or authorize execution. The broader physical-world
reasoning and embodied-intelligence project remains open.
