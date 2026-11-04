# Round 464: physical-transition sample

## Result

PASS. ABI v128 constructs a content-addressed training/evaluation sample from two
canonical physical-state bindings, an observed action record, and exact transition
timing.

For every shared state channel it computes

\[
\Delta x = x_1-x_0,
\qquad
\Delta X=[\underline{x}_1-\overline{x}_0,
          \overline{x}_1-\underline{x}_0].
\]

In the focused case, a nominal change of \(0.25\) with endpoint uncertainty widths of
\(0.1\) produces the conservative interval \([0.05,0.45]\). Five ticks at one tenth
second per tick are represented exactly as \(1/2\) second.

The observed action is typed by candidate, axes, units, values, value intervals, clock,
and interval. Commanded, measured, simulated, and virtual action sources remain
distinct. None is promoted to causal evidence.

## Evidence

- Native C/C++ suite: 131/131 passed.
- Focused ABI v128 verifier: all ten gates passed.
- The before/after state keys and units must match exactly and remain canonical.
- Noncurrent input produces a typed transition with no state deltas or action values.
- Crossed identities, schema drift, clock/tick mismatch, malformed action intervals,
  inconsistent exact time, nonfinite arithmetic, subtraction overflow, hidden tails,
  reserved fields, and aliases reject atomically.
- Installed package version 1.28.0 exposes ABI v128 to strict C17 consumers.

Machine-readable evidence is in `data/round-464-physical-transition-sample.json`.

## Claim boundary

The result proves temporal pairing, structural compatibility, exact elapsed time, and
action co-occurrence. It does not authenticate the action, establish causal attribution,
validate a dynamics model, prove sample representativeness, establish safety, or
authorize execution.
