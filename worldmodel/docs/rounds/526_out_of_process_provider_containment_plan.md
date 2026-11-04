# Round 526 preregistration: out-of-process provider containment

## Objective

Move the ABI v189 provider invocation into a separately launched, bounded worker
process so a crash, hang, invalid response, or protocol violation cannot corrupt the
host process. Preserve the content-addressed bundle and ABI v188 lifecycle semantics.
This round will not claim a universally secure sandbox or authorize deployment.

## Planned process and protocol contract

The presealed launch manifest will bind:

- exact ABI v189 bundle, loader certificate, executable, protocol, launcher,
  toolchain, operating-system policy, and resource-policy identities;
- one host-to-worker request channel and one worker-to-host response channel;
- fixed-size caller-owned messages with version, session identity, monotonically
  increasing sequence number, payload length, payload digest, and canaries;
- startup, ready, request, response, shutdown, exit, and resource-accounting receipts;
- wall-clock deadline, process-memory ceiling, message-size ceiling, request-count
  ceiling, and exactly-once termination policy; and
- explicit denial of inherited network, device, actuator, controller, and hardware
  handles.

## Preregistered gates

1. bind every predecessor, binary, protocol, launcher, OS policy, and resource policy
   by exact identity before process creation;
2. launch only the content-addressed worker from the canonical bundle path;
3. inherit only the two declared communication endpoints and no ambient handles;
4. accept only exact-version, in-sequence, length-bounded, digest-valid messages;
5. reproduce the sealed robot and virtual ABI v188 smoke transcripts out of process;
6. make worker crash, timeout, early exit, malformed response, stale response,
   duplicate response, oversized payload, and canary overwrite fail closed;
7. terminate and reap the worker exactly once on every completed path;
8. prove host output remains untouched on rejection and no provider pointer enters
   host address space;
9. distinguish unavailable worker, launch denial, timeout, resource exhaustion, and
   result-capacity abstention;
10. verify deterministic receipts for equivalent executions;
11. retain all network, device, actuator, controller, hardware, safety, deployment,
    policy, and execution prohibitions; and
12. report the exact OS containment primitives actually configured, leaving every
    stronger confinement property false unless directly tested.

## Controls

Positive controls will use robot and virtual test workers. Negative workers will
crash, hang, emit malformed or replayed messages, exceed declared bounds, mutate
canaries, leak a handle declaration, and violate shutdown order. Host survival and
post-failure recovery will be checked independently.

## Claim boundary

Passing will prove bounded process separation, protocol validation, crash/timeout
containment, and exact cleanup for the tested OS configuration. It will not prove
kernel security against a malicious binary, production-model quality, semantic
physics, causality, hard real-time performance, robot safety, deployment approval, or
execution authority. Strong sandbox claims require platform-specific confinement and
adversarial security evaluation beyond this round.
