# Round 628 plan: capability-bound variable embodiment gateway

Status: active; preregistered before implementation  
Predecessors: sealed Rounds 624-627  
Boundary: virtual software manifests, adapters, and independent authority

## Objective

Remove the fixed two-joint, effort-only assumption from the company deployment
boundary. Build an immutable embodiment manifest and capability handshake through
which the same reasoning/action contract can address different robot dimensions,
joint types, frames, limits, and typed command families without changing core world-
model mathematics.

The gateway, adapter, and virtual device must bind every state and action to the exact
manifest identity and negotiated capability set. An adapter may translate only units,
enumeration, signs, offsets, and declared command encodings. It may not silently
invent a controller that converts one physical action family into another.

## Frozen construction

Two materially different virtual embodiments are frozen:

1. `arm6_gripper`: six revolute arm joints plus one prismatic gripper channel, with
   typed joint-position, joint-velocity, joint-effort, and gripper-position actions.
2. `mobile_manipulator`: two continuous wheel joints, three revolute arm joints, and
   one prismatic gripper channel, with typed wheel-velocity, joint-position,
   joint-effort, and gripper-position actions.

Each embodiment has two vendor encodings with different enumeration, units, signs,
offsets, frames, clock origins, and command scales. A manifest compiler emits a
canonical ordered channel table, capability digest, resource envelope, and exact
authority policy. The independent gateway operates over declared channel dimensions
and typed bounds while retaining exact hold, latch, acknowledgement, outcome, and
zero-physical-authority semantics.

## Gates

1. Freeze exact schemas for embodiment source manifest, compiled manifest, capability
   offer/selection, canonical state, typed action, vendor command, acknowledgement,
   outcome, resource envelope, and authority.
2. Compile names, joint types, parent/child frames, dimensions, units, limits, command
   families, vendor mappings, and timing into a deterministic SHA-256-identified
   manifest; reject cycles, duplicates, disconnected channels, invalid units, missing
   limits, nonbijective mappings, and impossible capabilities.
3. Negotiate only the intersection of reasoning requirements, adapter support, device
   support, gateway policy, and embodiment limits. Bind the immutable selection to
   every subsequent state, decision, command, acknowledgement, and outcome.
4. Run two materially different embodiments and four vendor layouts for at least 30
   samples each. Canonical state parity must remain within `1e-10` per embodiment.
5. Exercise every frozen typed family. Reverse decoding must recover the same
   canonical action; unsupported family or dimension must abstain to exact hold.
6. Generalize the independent gateway beyond two effort channels while preserving
   Round 624 compatibility, virtual-active acknowledgement/outcome lifecycle, shadow
   non-dispatch, watchdogs, audit chaining, and false physical authority.
7. Unknown/duplicate channel, wrong joint type/unit/frame/family/dimension, stale or
   future state, replay/reorder, manifest/capability mismatch, nonfinite/out-of-range
   value, digest corruption, and expired negotiation must refuse atomically.
8. Adapter/device/compiler crash, hang, malformed, oversized, and nonfinite output
   must become gateway-owned persistent latches with exact typed hold and no reuse.
9. Channel permutation, proper frame rotation where applicable, sign convention,
   equivalent unit scaling, clock-origin shift, and capability enumeration order must
   preserve canonical state/action or the declared equivariant form.
10. Installed compiler, manifests, gateway, adapters, devices, examples, schemas,
    focused tests, strict warning-as-error build, predecessor audit, and the complete
    registered regression suite must pass.

## Claim boundary

This round may establish virtual, configuration-driven portability across multiple
dimensions and typed action families. It cannot establish arbitrary robots, dynamic
URDF/SDF correctness, controller synthesis, ROS 2, MoveIt, Nav2, CAN, EtherCAT,
serial drivers, network QoS, hard real time, HIL, real devices, actuator calibration,
electrical safety, safety certification, or physical execution authority.
