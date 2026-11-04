# Round 485: exact finite-scenario minimax action witness

## Result

PASS. ABI v149 applies the robust decision rule

\[
a^*=\arg\min_{a\in\mathcal A}\max_{w\in\mathcal W}C(a,w)
\]

to an ABI v148 current, persistence-qualified action and an explicitly supplied
finite candidate-by-scenario loss matrix. Every active loss is a canonical signed
rational number. Comparisons use an exact continued-fraction algorithm rather than
overflow-prone cross multiplication.

The focused fixture produced:

| Candidate | Losses over scenarios 11, 12, 13 | Worst loss | Witness scenario |
|---:|---:|---:|---:|
| 10001 | `1/2, 5/1, 1/1` | `5/1` | 12 |
| 20001 | `3/2, 4/1, 1/2` | `4/1` | 12 |
| 30001 | `2/1, 6/1, 1/1` | `6/1` | 12 |

Candidate 20001 is therefore the unique minimax candidate, so its typed action
payload is witnessed without acquiring execution authority. A different winner, a
minimax tie, and an unavailable upstream action produce three distinct accepted
abstentions.

## Verification

- Native C/C++ suite: 152/152 passed.
- Focused ABI v149 verifier: all ten gates passed.
- The complete matrix and current action are independently content-bound.
- Candidate worst losses and their deterministic first worst scenarios are preserved.
- Exact comparison covers negative losses and the `INT64_MIN` numerator boundary.
- Duplicate or unordered IDs, absent current candidates, zero or noncanonical
  denominators, hidden cells, altered summaries, nonfinite action values, crossed
  identities, reserved fields, and aliases reject atomically.
- Repeated evaluation is byte-deterministic.
- Package version 1.49.0 exposes ABI v149.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v149 headers are byte-identical (SHA-256
  `56F2056E6303A1F5340F3ED2244D5CCC3CDC9F50A97DBFB6BB597A68C7F230DC`).

Machine-readable evidence is in
`data/round-485-exact-finite-scenario-minimax-action-witness.json`.

## Claim boundary

Passing proves exact minimax optimality only inside the supplied finite candidates,
supplied finite scenarios, and declared loss semantics. It does not prove scenario
completeness, loss-model truth, adversary realizability, global or continuous-action
optimality, safety, controller authority, hardware approval, or execution authority.
