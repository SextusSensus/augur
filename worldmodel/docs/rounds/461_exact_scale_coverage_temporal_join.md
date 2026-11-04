# Round 461: exact-scale coverage-temporal join

## Result

PASS. ABI v125 joins the coverage-qualified temporal proposal with the independently
verified exact clock-scale receipt for the identical ABI v110 replay. The output carries
elapsed time as a canonical reduced rational rather than relying on floating-point time
alone.

For the focused valid case,

\[
\Delta t = 10\ \text{ticks}\times\frac{1\ \text{second}}{10\ \text{ticks}}
         = \frac{1}{1}\ \text{second}.
\]

The implementation cancels common factors before multiplication, checks unsigned
overflow, reduces the result, and compares it with both the exact receipt and the
floating replay fields. It content-binds both parents and requires agreement on replay,
candidate (when actionable), physical context, target embodiment, action space, live
state, clock domain, and elapsed ticks.

## Evidence

- Native C/C++ suite: 128/128 passed.
- Focused ABI v125 verifier: all nine gates passed.
- Either statistical/temporal or exact-scale abstention produces a typed, value-empty
  proposal.
- Crossed identities, malformed states, noncanonical fractions, inconsistent exact
  arithmetic, hidden tails, reserved fields, and output/input aliases reject atomically.
- The installed package reports version 1.25.0 and ABI v125.

The new join also exposed and corrected an ABI v124 lineage omission: the validated
seconds time-unit was not copied into its output certificate. ABI v125 refused that
incomplete certificate until the unit was propagated.

Machine-readable evidence is in
`data/round-461-exact-scale-coverage-temporal-join.json`.

## Claim boundary

This proves exact rational duration for the same recorded replay and preserves the
conditional coverage evidence. It does not establish that the caller-supplied clock
scale is physically accurate or stable, that the recorded sample is fresh now, that
the statistical assumptions are true, or that an action is safe or authorized for
execution.
