# Round 345: atomic floating whole-body physical certificate

## Result

Accepted: **PASS, 10/10 preregistered gates**. The canonical artifact is
`data/round-345-atomic-floating-physical-certificate.json`.

## Atomic composition result

ABI v15 composes rigid-tree inverse dynamics, floating-base contact-wrench
feasibility, actuator effort-speed limits, electrothermal state, and shared-source
state in one fixed-capacity transaction. The articulated root reaction is not
accepted from the caller: the transaction derives the root `[moment, force]`
spatial wrench, transforms it into world `[force, moment]` about the base origin,
and inserts it into Newton-Euler contact balance.

The analytic fixture derives required world wrench
`[0.4, -0.1, 98.1, 0, 0, -0.11]`. Embedded dynamics, contact, actuator,
electrothermal, and shared-source records are each byte-exact with standalone
replays formed from the same derived upstream values.

Isolated blocker results are contact `1`, actuator `4`, current `8`, voltage `16`,
winding `32`, case `64`, source `128`, and source-plus-SOC `384`. The simultaneous
fixture retains `253`, covering contact through source without short-circuiting.
Contact-solver iteration exhaustion reports blocker `2` and never commits state.
Exposure, thermal, and source state commit only when the whole certificate passes.

Mechanical, electrical, thermal, and source closure residuals are respectively
`0`, `-2.7756e-17`, `1.3628e-13`, and `5.2068e-14`. ABI-v15 request/input/
certificate/summary sizes are `56 / 224 / 18,640 / 80` bytes. Sampled median/p99
is `102 / 176.018 us`; this is not WCET.

The first sealed blocker run used a peak limit below its continuous limit. The
native API correctly treated that model as structurally invalid and published
nothing; the fixture was replaced with a valid ordered but infeasible envelope.
A later strengthened parity run exposed a one-ULP verifier artifact from recovering
the root reaction by subtracting rounded summary values. Replaying the direct
standalone root-wrench transform gives exact byte parity. Native logic and physical
thresholds were unchanged in both corrections.

## Claim boundary

This establishes an atomic feasibility certificate conditional on declared stable
contacts and declared physical parameters. It does not establish contact
occurrence, persistence, compliance, impact transition, terrain or parameter
truth, controller tracking, middleware, WCET, hardware safety, deployment, or
execution authority. It remains proposal-only and runtime/hardware/execution false.
