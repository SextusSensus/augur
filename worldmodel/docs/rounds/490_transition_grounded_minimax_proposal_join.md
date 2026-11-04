# Round 490: transition-grounded minimax proposal join

## Result

PASS. ABI v154 establishes one content-addressed chain from physical transition
hypotheses, through exact dimensioned losses, to the finite minimax action proposal.
The join does not trust the upstream winner: it independently recomputes every
candidate's worst scenario and the minimax tie set with overflow-free rational
comparison.

The focused fixture produced:

| Quantity | Exact value |
|---|---:|
| candidates | 3 |
| scenarios per candidate | 3 |
| independently checked cells | 9 |
| candidate 10001 worst loss | `5/1` |
| candidate 20001 worst loss | `4/1` |
| candidate 30001 worst loss | `6/1` |
| unique minimax candidate | 20001 |
| limiting scenario | 12 |

The certificate preserves the winning candidate's action-descriptor identity and all
three associated transition-hypothesis identities. This lets an integrating company
trace the proposal back to the exact body/action adapter and counterfactual physical
rollouts that were evaluated.

## Verification

- Native C/C++ suite: 157/157 passed.
- Focused ABI v154 verifier: all eight gates passed.
- Unavailable transition-derived loss evidence, unavailable minimax witness, and a
  nonunique minimax set produce distinct accepted abstentions.
- Crossed matrix content, cost semantics, candidate/scenario order, altered rational
  cells, altered summaries, hidden fields, identities, reserved fields, and output
  aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.54.0 exposes ABI v154.
- The independently configured installed-package C example compiled, linked, and ran.
- Installed and source ABI v154 headers are byte-identical (SHA-256
  `39618D66A3EC1989C75D8E5A731211CD2E54CE01AEC2B7583988826EE2828FC2`).

Machine-readable evidence is in
`data/round-490-transition-grounded-minimax-proposal-join.json`.

## Claim boundary

Passing proves only that the proposed candidate is the unique minimax choice over the
supplied finite candidates and scenarios, using costs exactly derived from the bound
transition intervals and declared objective. It does not prove objective validity,
preference correctness, dynamics truth, causal identification, real-world scenario
completeness, global optimality, safety, or execution authority.

