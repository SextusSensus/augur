# Round 385: conjunctive constraint reasoning

## Result

**PASS.** ABI v49 composes finite ABI v48 constraint results under conservative logical
conjunction while preserving missing evidence and geometric-only provenance.

## Verified logic

- all satisfied $\rightarrow$ satisfied;
- any violation $\rightarrow$ violated;
- otherwise, any missing query $\rightarrow$ no decision;
- otherwise, any indeterminate query $\rightarrow$ indeterminate;
- violation dominates missing evidence;
- missing evidence dominates indeterminacy when no violation exists;
- any geometric-only constituent makes the source class geometric-only;
- query permutation preserves the canonical decision and sorted constraint IDs.

Mixed states, duplicate constraint/result references, and invalid outcomes fail rather than
being composed. The certified-chain entry point replays ABI v48; the direct finite-result
entry point isolates and verifies the pure conjunction algebra.

Implementation: `native/worldmodel_constraint_conjunction.cpp`. Verifier:
`experiments/385_constraint_conjunction_harness.py`. Receipt:
`data/round-385-constraint-conjunction.json`. Native/C17 suite: 52/52.

## Claim boundary

Conjunction does not validate the physical margin functions, prove independence, rank or
select actions, or authorize robot motion.

