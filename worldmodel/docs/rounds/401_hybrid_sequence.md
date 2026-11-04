# Round 401: finite hybrid-sequence composition

## Result

**PASS.** ABI v65 composes up to eight replay-bound ABI v64 mode transitions into one
ordered, finite-horizon proposal with exact local-certificate continuity at every
adjacent boundary.

## Evidence

- the verified sequence is `77 -> 88 -> 99` at event times `100 < 200`;
- each ABI v64 transition is independently replayed and byte-bound before composition;
- the target local certificate of one transition must equal the next source certificate
  byte for byte, and adjacent mode identities must agree;
- transition and event-sample identities are unique, and event times strictly increase;
- clock domain, embodiment, state sample, candidate, and action space are common;
- total event horizon is computed without signed arithmetic and bounded by the request;
- the acyclic policy rejects a return to mode `77`, while the explicit cycles-allowed
  policy accepts the same well-formed cycle;
- an authentic infeasible ABI v64 component propagates to sequence abstention rather
  than becoming malformed evidence;
- reordered transitions, equal timestamps, duplicate transitions, broken adjacency,
  horizon excess, and common-identity mismatches fail atomically;
- no runtime activation, hardware approval, command delivery, or execution authority;
- package 0.65 advertises ABI v65; native/C17 suite passes 68/68.

Implementation: `native/worldmodel_hybrid_sequence.cpp`. Verifier:
`experiments/401_hybrid_sequence_harness.py`. Machine receipt:
`data/round-401-hybrid-sequence.json`.

## Scientific interpretation

This is a finite hybrid execution *certificate composer*, not a learned event detector.
It gives a deterministic proof obligation for stitching continuous local reachable tubes
across supplied discrete resets. Exact adjacency prevents silently replacing the
post-reset uncertainty set with a more convenient next-mode initial set. Explicit cycle
policy prevents a sequence from hiding revisitation semantics.

## Claim boundary

ABI v65 does not prove that the declared mode graph is complete, that guards cover every
reachable event state, that alternative transitions are safe, or that event observations
are true. A maximum of eight transitions cannot establish unbounded-horizon behavior.
The contract does not generally exclude chattering or Zeno executions, validate a robot
controller, approve hardware, deliver commands, or authorize execution.

