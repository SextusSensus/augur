# Round 231: Adaptive-Precision Persistent Contact

Result: **PASS**, 12/12 gates.

A metered tolerance ladder now requires consecutive frictional impulses and next
states to agree before a transition is authoritative. Without weakening Round
230's `2e-10` gates, maximum static weight-support error falls from `1.925e-9` to
`2.07e-12` and static state error to `8.83e-13`. Of 12 static scale/timestep
cases, three certify at `1e-10`, one at `1e-12`, and eight require `1e-14`.

Stick transmission error is `1.14e-14`, stick motion `3.06e-15`, slip saturation
and zero-friction errors are zero, lift-off certifies, and one-second timestep
spread remains `7.42e-14`. All 200 recursive transitions certify with maximum
state/constraint certificate `6.78e-12`. Refinement work is exactly accounted at
4,992,000 matrix terms. Invalid ladders and unresolved precision return no state.

This repairs strict numerical authority for the analytical persistent chain, but
the compute cost is not a wall-clock real-time result. Arbitrary conditioning,
sensing, learned forces, control, native simulator parity, hardware safety, and
deployment authority remain unresolved.
