# Round 449 preregistration: actuation telemetry evidence boundary

## Objective

Define a platform-neutral, content-bound evidence interface through which a robot,
simulator, or virtual experience can report command transmission, device acceptance,
and measured post-command state as distinct events. Join that evidence to ABI v112
without allowing the reasoning library itself to transmit commands or assert that
untrusted telemetry is physically true.

## Preregistered gates

1. require explicit device, session, command-sequence, clock, timestamp, embodiment,
   action-space, axis, unit, and measurement identities;
2. represent transmitted, accepted, attempted, and measured stages separately and
   require monotonic stage ordering;
3. content-bind ABI v112 proposal provenance and exact command channels;
4. distinguish missing evidence (abstention) from malformed or contradictory evidence
   (atomic rejection);
5. preserve source type so hardware, simulation, and virtual-experience telemetry cannot
   be silently conflated;
6. reject stale identities, mixed devices/sessions/clocks, reordered axes, nonfinite
   measurements, hidden tails, invalid stage order, reserved data, and aliases;
7. expose deterministic C17 ABI v113 while granting no command transmission, controller,
   runtime, hardware-approval, policy, safety, or execution authority.

## Claim boundary

Passing will prove structural and lineage consistency of supplied telemetry. It will not
authenticate the producer, prove sensor calibration, establish that hardware really
moved, certify tracking or safety, or authorize future commands. Cryptographic producer
attestation and calibrated measurement residuals remain separate later stages.
