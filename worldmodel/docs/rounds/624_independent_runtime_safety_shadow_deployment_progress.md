# Round 624 independent runtime safety and shadow deployment: sealed progress

Status: sealed on 2026-08-17  
Reasoning subject: ABI v269  
Virtual plant: PyBullet DIRECT

The preregistered runtime gateway is implemented as a separately executing,
standard-library-only process. It imports no WorldModel reasoning implementation and
owns frame validation, freshness, sequence lineage, physical envelopes, watchdogs,
stop latching, reset authorization, virtual dispatch, and hash-chained audit state.

## Verified slices

- The frozen v2 protocol defines sensor, reasoning proposal, gateway decision,
  virtual acknowledgement, measured outcome, and reset frames. Exact fields,
  identities, SHA-256 payload digests, monotonic sequences, predecessor links, finite
  numeric requirements, and virtual-only authority are enforced.
- Five complete shadow cycles accept valid reasoning proposals but emit exact hold and
  zero non-hold dispatches. Three nominal virtual-active cycles dispatch only the
  allowlisted joint-effort family and receive sequenced acknowledgements and outcomes.
- Three further virtual-active cycles invoke the ABI v269 reasoning process and then
  use measured PyBullet DIRECT results: one floating prismatic action and two
  frictional two-contact order variants. All gateway round trips satisfy the frozen
  0.025 s bound in the focused run.
- Joint position, velocity, effort, base linear/angular speed, workspace, contact
  impulse, friction coefficient, kinetic energy, accumulated work, command work, and
  uncertainty envelopes are enforced outside the reasoning process.
- Missing, extra, stale, future, duplicate, reordered, malformed, nonfinite,
  digest-corrupted, identity-mismatched, and lineage-mismatched sensor, proposal,
  acknowledgement, and outcome data fail closed without a partial command.
- Missing acknowledgement and missing measured outcome are distinguished by separate
  watchdog states. Reasoner/plant crash, timeout or hang, oversized output, malformed
  JSON, and nonfinite output all become exact hold plus a gateway-owned latch.
- Protective-stop and emergency-stop inputs latch without consulting proposal
  content. Later safe frames never self-clear. Clearing requires three consecutive
  safe frames plus a fresh reset from the distinct reset authority bound to the
  current latch audit hash; wrong authority, lineage, timing, or recovery count fails.
- Every gateway decision binds the exact sensor and proposal digests into a SHA-256
  predecessor chain. Exact replay is byte-stable; proper world-frame rotation, joint
  axis/action sign transformation, and plant scenario-order reversal preserve the
  declared decisions or equivariant commands while maintaining valid audit lineage.
- The source and installed package produce byte-identical evidence SHA-256
  `D41572619D7E49D98207C028B041CBAAADB08DD9CB9E860221E4F3BB10C2D71A`.
  The gateway SHA-256 is
  `CA064E5EF2DBD90E181E6DC0B424A6B0B129EEE8EF29C8FB9CD5C7643F042940`.
- The strict warning-as-error Release build passes. The current focused CTest passes,
  and the complete registered suite passes 383/383 in 830.86 seconds. Installed
  gateway, transport, config, schema, worker, protocol, and ABI v269 runner execute
  from the relocatable package.

## Seal audit

- Gates 1-2: shadow is non-dispatching; virtual-active is allowlisted, acknowledged,
  outcome-checked, and tied to the independent PyBullet plant.
- Gates 3-4: framed data, process, timeout, replay, and output faults fail closed with
  exact hold, no partial command, and an independent latch.
- Gates 5-6: all preregistered state/action/contact/energy/uncertainty envelopes and
  stop/reset rules are enforced outside the reasoning provider.
- Gates 7-8: nominal/contact/friction multi-cycle traces, timing, deterministic replay,
  frame/axis/order transformations, and canonical audit lineage pass.
- Gate 9: installed artifacts, process isolation, predecessor Round 623 evidence,
  strict build, focused test, and 383/383 complete regression pass.

Score change: simulator/hardware integration 48% -> 53% (+0.25) and independent
safety supervisor 44% -> 54% (+0.50). Overall moves from 87.22% to **87.97%**
(public shorthand 88%). Actual training remains 2%.

This establishes an independently executing fail-closed software gateway and bounded
virtual deployment trace. It does **not** establish a safety-rated controller,
electrical independence, safety integrity level, real-time certification, physical
braking performance, stop category, HIL, ROS 2, real sensors, real actuators, real
emergency-stop ownership, real-robot deployment, or permission to control hardware.
