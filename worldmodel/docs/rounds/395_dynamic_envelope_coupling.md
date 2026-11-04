# Round 395: dynamic envelope coupling

## Result

**PASS.** ABI v59 couples the ABI v58 temporal envelope to a bounded dense dynamics model
and requires the complete generalized-force interval to remain within continuous limits.

## Evidence

- each acceleration magnitude becomes the conservative symmetric interval `[-a,+a]`;
- dense interval mass contributions are combined with explicit bias, gravity, contact,
  and disturbance intervals using outward expansion;
- all five dynamics-term presence bits are mandatory—no omitted term defaults to zero;
- interval mass matrices must be symmetric and strictly diagonally dominant using diagonal
  lower bounds and off-diagonal magnitude upper bounds;
- force-interval escape produces abstention with no candidate;
- row permutation produces a byte-identical channel-ordered receipt;
- missing/duplicate/unknown channels, incomplete terms, malformed intervals,
  nonsymmetry, inadequate SPD evidence, and state mismatch fail atomically;
- upstream temporal abstention propagates without reading dynamics rows;
- no command, device I/O, hardware approval, or execution authority;
- package 0.59 advertises ABI v59; native/C17 suite passes 62/62.

Implementation: `native/worldmodel_dynamic_envelope_coupling.cpp`. Verifier:
`experiments/395_dynamic_envelope_coupling_harness.py`. Machine receipt:
`data/round-395-dynamic-envelope-coupling.json`.

## Mathematical disclosure

ABI v58 supplies acceleration magnitudes, not signed acceleration trajectories. ABI v59
therefore uses symmetric acceleration intervals, which is sound but can overestimate
force. Strict interval diagonal dominance is sufficient for every point matrix in the
enclosure to be positive definite; it is not necessary, so some valid models will be
rejected. Ordinary interval multiplication also loses cross-term dependencies.

## Claim boundary

ABI v59 trusts supplied model and parameter bounds. It does not prove model fidelity,
capture undeclared nonlinear or impact behavior, guarantee tracking or closed-loop
stability, validate thermal/electrical capacity, communicate with hardware, approve a
robot, or authorize execution.

