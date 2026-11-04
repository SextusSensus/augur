# Round 624 plan: independent runtime safety and shadow deployment

Status: sealed on 2026-08-17; preregistered before implementation  
Reasoning subject: ABI v269  
Virtual plant: Round 623 PyBullet DIRECT worker

## Objective

Place the sealed physical-world reasoning path behind an independently executing
runtime gateway that owns timing, freshness, command-envelope, stop, latch, and audit
decisions. Demonstrate shadow and bounded active operation against the independent
virtual plant without representing this software as a safety-rated controller.

## Construction

Define a frozen framed protocol for sensor state, reasoning proposal, supervisor
decision, virtual command acknowledgement, and measured post-command state. The
reasoning process may propose typed actions but cannot clear a latch, suppress a
watchdog, acknowledge itself, or issue a protective-stop output. A separate gateway
process will validate lineage and timing, enforce configured state/action/contact
envelopes, convert accepted proposals only to the declared virtual command family,
and otherwise emit exact hold plus a latched stop request. Every transition will be
hash chained and explicitly analysis-only or virtual-only.

The frozen configuration is
`configs/round624_runtime_safety_shadow_deployment.json`; its six exact frame
families are defined by `schemas/round624_runtime_frame.schema.json`. JSON numbers
must additionally be finite (JSON Schema alone does not express that runtime rule).
Every input carries a digest over the frame with `payload_digest` omitted. Sensor,
proposal, acknowledgement, outcome, and reset sequences are independently monotonic;
cross-frame sequence fields bind each transition to its predecessor. A decision is
hash-chained from the preceding gateway decision and never grants physical execution.

In `shadow` mode the gateway always emits exact hold, even when a proposal is safe.
In `virtual_active` mode only the frozen `joint_effort` family can produce a non-hold
virtual dispatch. Any schema, digest, identity, time, sequence, lineage, envelope,
process, acknowledgement, or outcome fault causes exact hold and latches a protective
stop. Protective-stop and emergency-stop inputs also latch without consulting the
reasoning proposal. A latch can clear only after three consecutive fully safe sensor
frames and a fresh, correctly digested reset frame from the distinct frozen reset
authority that names the current latch audit hash.

## Gates

1. Shadow mode evaluates complete sensor-to-proposal-to-supervisor cycles while
   dispatching exactly zero non-hold commands.
2. Bounded virtual-active mode dispatches only allowlisted commands to the independent
   PyBullet process and validates sequenced acknowledgements plus measured outcomes.
3. Missing, stale, future, reordered, duplicate, malformed, nonfinite, or identity-
   mismatched sensor/proposal/acknowledgement frames fail closed.
4. Injected reasoning or plant crash, timeout, hang, oversized output, and replay
   produce hold plus a gateway-owned latched stop; no partial command escapes.
5. Joint position/velocity/effort, base speed, workspace, contact impulse, friction,
   energy/work, and uncertainty envelopes are enforced outside the reasoning model.
6. Protective and emergency inputs latch independently of proposal content. Safe
   later frames do not self-clear; recovery requires a distinct authorized reset
   transaction and never creates safety-rated authority.
7. Nominal, contact, and friction scenarios complete deterministic multi-cycle shadow
   and virtual-active traces with bounded latency and zero hazardous dispatches.
8. Proper frame, axis-sign, scenario/contact order, time-origin, and replay
   transformations preserve decisions and canonical audit lineage.
9. Installed runtime artifacts, process isolation, strict build/lint, predecessor
   Round 623 evidence, focused tests, and complete regression pass.

## Claim boundary

This round can establish a fail-closed software gateway and virtual deployment trace.
It cannot establish real-time certification, electrical independence, safety
integrity level, hardware watchdogs, stop category, braking performance, HIL, ROS 2,
real sensors, real actuators, real emergency-stop ownership, or permission to control
physical hardware.
