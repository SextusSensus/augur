# Round 629 plan: pinned ROS 2 DDS typed lifecycle bridge

Status: preregistered before implementation and sealed 10/10 on 2026-08-17

## Question

Can the sealed Round 628 capability-bound state/action contract cross an actual,
maintained robotics middleware boundary—ROS 2 Jazzy over DDS—between independently
executing processes without weakening identity, timing, typed-capability, shadow,
watchdog, or fail-closed semantics?

## Frozen environment and claim boundary

- Runtime: official `ros:jazzy-ros-base` Linux/amd64 image pinned to
  `sha256:1dfbed5c7ae2dcbe90f8689476adaac21c8da866738f44dec45c01669d91c40b`.
- Middleware must be the image's actual ROS 2 graph and DDS RMW; direct sockets,
  in-memory queues, file polling, and a ROS-shaped mock cannot satisfy the gate.
- The bridge supports both Round 628 embodiments and all eight compiled typed
  capabilities, but all endpoints remain virtual.
- No score is awarded until every gate passes from a fresh pinned container run,
  installed execution passes, and the complete predecessor regression remains green.
- This round cannot claim a real robot, driver, HIL, fieldbus, hard real time,
  safety certification, or physical execution authority.

## Frozen topology

Four independently supervised ROS 2 nodes communicate only through the ROS graph:

1. `state_source`: publishes typed canonical state and heartbeat.
2. `reasoning_client`: consumes state and publishes a typed proposal.
3. `safety_gateway`: owns capability/lifecycle verification and publishes command,
   hold, fault, acknowledgement expectation, and terminal audit state.
4. `virtual_device`: consumes commands and publishes acknowledgement and outcome.

Each run uses a unique `ROS_DOMAIN_ID`, exact topic/service names, bounded discovery
time, explicit QoS, and source/session/cycle/manifest/selection identities.

## Ten seal gates

1. **Pinned real middleware:** prove the exact image digest, ROS distribution, RMW
   implementation, graph nodes, topics, publishers, and subscribers from runtime
   introspection.
2. **Exact interface package:** build and install versioned ROS interfaces for state,
   proposal, command/hold, acknowledgement, outcome, heartbeat, and fault/audit
   records; reject unknown fields through semantic validation at every boundary.
3. **Two-embodiment typed conformance:** transport both embodiments and all eight
   typed capabilities with exact channel order, SI dimensions, bounds, manifest
   identity, selection identity, and near-machine-precision numeric parity.
4. **Lifecycle closure:** complete at least 32 state-to-proposal-to-command-to-
   acknowledgement-to-outcome cycles across four vendor layouts with unique,
   hash-linked receipts and no stale or cross-cycle acceptance.
5. **Shadow non-dispatch:** complete at least eight shadow cycles that publish an
   explicit semantic hold and cause exactly zero device commands.
6. **QoS and timing:** verify reliable transient contract/config delivery and bounded
   volatile lifecycle traffic; detect deadline, lifespan, freshness, clock-origin,
   sequence, and heartbeat violations without advancing the cycle.
7. **Communication/process faults:** independently kill, hang, disconnect, delay,
   duplicate, reorder, corrupt, oversize, and publish nonfinite data from every
   untrusted role; each atomic case must latch a typed hold/fault with zero dispatch.
8. **Discovery/restart isolation:** prove bounded late discovery, participant restart,
   epoch renewal, stale durable-sample exclusion, domain isolation, and no authority
   recovery without a fresh capability lifecycle.
9. **Transformation and replay:** vendor order, channel order, axis sign, unit scale,
   clock origin, capability order, node start order, and DDS participant enumeration
   transformations must preserve canonical semantics and evidence identity.
10. **Packaging and regression:** source and installed container executions must be
    byte-identical; strict host build, pinned clean-container build, Round 624 and 628
    predecessor audits, and the complete registered suite must pass.

## Mandatory evidence

- Pinned image manifest and runtime introspection receipt.
- Interface definitions and exact semantic schemas.
- Nominal, shadow, QoS/timing, adversarial, restart/isolation, transformation, and
  installed-run JSON evidence.
- Raw ROS graph/topic/QoS inventory, node exit statuses, bounded timeout receipts,
  and deterministic evidence hashes.
- Explicit `physical_execution_authorized: false` in every authority-bearing record.

## Falsification conditions

The round fails if any claimed lifecycle bypasses ROS 2/DDS, any stale/malformed or
unauthorized sample reaches the virtual device, shadow mode dispatches, a fault
advances cycle state, evidence depends on node enumeration/start order, the pinned
image cannot reproduce the run, or predecessor behavior regresses.
