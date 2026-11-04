# Round 223: Impulse-Response Contact-Operator Adapter

Result: **PASS**, 10/10 gates.

Two independent local backends produce frictional solver operators from 168
planar chain, branching, and cyclic scenes through 16 contacts. Direct Jacobian
assembly is compared with black-box unit-impulse stepping and relative-velocity
observation. Across 2,376 probe calls, maximum matrix/demand differences are
`1.78e-15/2.22e-16`; friction is identical. Feeding both operators into the Round
222 solver gives maximum impulse/objective differences `9.33e-14/4.45e-16`.

Global rotation crosses analytic-to-probe backends with matrix error `5.47e-16`.
Body and contact relabeling errors are each `8.89e-16`, zero velocity gives zero
demand, probing is deterministic, and call accounting is exact. Sign reversal,
response gain, and omitted-compliance corruption all return operator-mismatch
abstention with no transferable operator. Invalid frames, indices, mass, friction,
and compliance fail closed. An initial harness failure was traced to remapping the
`-1` ground sentinel as a negative array index; the invariant test was repaired
without changing scenes, tolerances, backends, or gates.

This establishes a simulator-style extraction interface between velocity dynamics
and frictional reasoning. Both backends are local analytical implementations; no
external engine, sensor-derived scene, engine-specific semantics, deformable
contact, real-time latency, hardware safety, or deployment authority is proven.
