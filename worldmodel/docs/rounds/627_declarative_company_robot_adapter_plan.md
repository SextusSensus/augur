# Round 627 plan: declarative company robot adapter

Status: active; preregistered before implementation  
Predecessors: sealed Rounds 624-626  
Boundary: software adapter and virtual device conformance

## Objective

Build a vendor-neutral deployment boundary that lets a robotics company describe its
robot telemetry and action interface with configuration rather than modifying the
world-model mathematics. The adapter must translate vendor joint names, ordering,
units, signs, zero offsets, frames, timestamps, limits, and command encodings into one
canonical state/action contract, then translate a gateway-approved canonical action
back to the exact vendor command layout.

Two materially different vendor layouts must map to the same canonical physical
state and equivariant action. Round-trip receipts must bind the original vendor frame,
configuration identity, canonical state, reasoning decision, gateway result, and
vendor command. Invalid or stale configurations/data must abstain and hold without
partial output.

## Frozen construction

The first canonical embodiment is a fixed base with two revolute joints, named
`shoulder` and `elbow`, expressed in SI radians, radians/second, newton-metres, and a
right-handed z-up world. Vendor Alpha publishes degrees in `[shoulder, elbow]` order
with positive axes. Vendor Beta publishes encoder ticks in `[axis_b, axis_a]` order,
uses a negative elbow axis, nonzero zero offsets, and different command scaling.

Both virtual devices evolve the same bounded deterministic physical trajectory. The
adapter configuration is immutable and SHA-256 identified. The core adapter imports
neither vendor implementation. Vendor processes import neither adapter nor reasoning
implementation. All authority remains virtual-only behind the Round 624 gateway.

## Gates

1. Frozen canonical state/action, adapter configuration, vendor telemetry, vendor
   command, receipt, frames, units, clocks, bounds, identities, and authority schemas.
2. Declarative mappings cover joint name/order, unit scale, sign, zero offset, effort
   scale, frame ID, timestamp scale/offset, and command family without code hooks.
3. Independently executing Alpha and Beta virtual devices emit materially different
   layouts for at least 30 samples of the same canonical two-joint trajectory.
4. Both layouts map to numerically identical canonical state within the frozen
   tolerance; source/config identities and original bytes remain audit-bound.
5. One canonical bounded action maps back through both adapters and produces the
   declared vendor-specific equivariant commands; reverse decoding recovers the same
   canonical action within tolerance.
6. The canonical state feeds the reasoning/action boundary and every non-hold vendor
   command requires a fresh independent gateway decision. Shadow mode emits no vendor
   actuation; virtual-active requires acknowledgement and measured outcome.
7. Unknown joint, duplicate joint, missing field, extra field, wrong unit/frame,
   nonfinite value, out-of-range state/action, stale/future time, replay/reorder,
   config mismatch, and digest corruption refuse atomically to exact hold.
8. Device/adapter crash, hang, malformed, oversized, and nonfinite output become a
   gateway-owned latch. No stale canonical state or partial vendor command is reused.
9. Joint enumeration permutation, axis sign change, equivalent unit rescaling, and
   time-origin shift preserve canonical state/action or the declared equivariant form.
10. Installed adapter, configs, schemas, two device processes, examples, focused
    tests, strict build, predecessor audit, and complete regression suite pass.

## Claim boundary

This round can establish declarative software portability across two virtual vendor
layouts. It cannot establish support for arbitrary robots, an actual vendor SDK,
ROS 2, CAN/EtherCAT/serial drivers, network QoS, hard real time, HIL, real devices,
actuator calibration, electrical safety, safety certification, or physical authority.
