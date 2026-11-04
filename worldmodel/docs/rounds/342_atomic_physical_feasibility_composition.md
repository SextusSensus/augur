# Round 342: atomic physical-feasibility composition

## Result

Accepted: **PASS, 10/10 preregistered gates**.

The sealed artifact is
`data/round-342-atomic-physical-feasibility-composition.json`.

## Atomic certificate

ABI v12 executes geometry, joint-rate feasibility, inverse dynamics, actuator
effort-speed feasibility, and electrothermal feasibility in one fixed-capacity
transaction. Actuator observations are derived internally from ABI-v9 generalized
efforts and declared joint velocities. Electrothermal motor effort and speed are
derived internally from ABI-v10 results; caller ambient records cannot override
them. Candidate/model/trajectory identities and a caller-supplied evidence hash
are bound into the result.

An all-clear transaction commits caller-owned next peak-exposure and thermal
states. A structurally valid but physically infeasible transaction publishes its
complete immutable certificate and all blocker witnesses but leaves both mutable
next-state arrays byte-identical. A structurally invalid call publishes nothing.
This resolves an ambiguity in the preregistration: infeasible evidence must be
retained to explain rejection, while unaccepted state transitions must not commit.

Eight independent physical blocker bits pass: external collision `1`, self-
collision `2`, joint rate `4`, actuator envelope `16`, current `32`, voltage `64`,
winding temperature `128`, and case temperature `256`. Their simultaneous fixture
reports the full bitset `503`, while every domain retains nonzero work and its
subcertificate. Invalid inverse dynamics is treated correctly as structural model
failure, not a physical bit: the call fails without output.

Embedded ABI-v10 and ABI-v11 records are byte-exact with standalone evaluation on
identical derived inputs and identities. Six structural mismatch/capacity/
identity/hash/dynamics cases fail without modifying certificate, summaries, or
state. ABI-v12 request/input/certificate/summary sizes are
`56 / 288 / 13,720 / 72` bytes. Sampled median/p99 is
`156.95 / 219.266 us`; this is not WCET.

## Claim boundary

This establishes one coherent proposal certificate for declared geometry,
trajectory, rigid-body, actuator, bus, and prior-state inputs. It does not
establish parameter/sensor truth, perception, floating-base contact stability,
shared-bus or battery dynamics, tracking, middleware, WCET, hardware safety,
deployment, or authority. It remains proposal-only and runtime/hardware/execution
false.
