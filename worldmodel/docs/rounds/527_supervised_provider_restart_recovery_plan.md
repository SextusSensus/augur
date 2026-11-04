# Round 527 preregistration: supervised provider restart and state recovery

## Objective

Add a bounded supervisor above ABI v190 so a failed company provider can restart
without publishing stale output, duplicating a request, silently losing model memory,
or exceeding a fixed retry budget. Recovery remains offline and grants no execution
authority.

## Preregistered gates

1. bind the exact ABI v190 certificate, worker, checkpoint schema, restart policy,
   clock, supervisor, toolchain, and OS policy;
2. checkpoint caller-owned provider memory after every acknowledged step;
3. bind checkpoint bytes, step, request, and preceding-checkpoint identities;
4. publish no output until response validation and checkpoint commit both succeed;
5. terminate and reap a failed worker before restarting;
6. restore the exact last committed checkpoint into a fresh worker;
7. replay at most one uncommitted request with the same idempotency key;
8. reproduce the uninterrupted transcript after one injected failure;
9. reject stale, future, corrupted, cross-session, or cross-provider checkpoints;
10. enforce maximum attempts, exponential backoff, and total deadline;
11. open a circuit after exhaustion and require a new recovery epoch;
12. prove no duplicate committed output and no skipped or reordered step;
13. make equivalent recovery histories yield deterministic semantic receipts; and
14. retain all network, device, actuator, controller, hardware, safety, deployment,
    policy, and execution prohibitions.

## Controls

Positive controls will recover robot and virtual transcripts after a crash at each
commit boundary. Negatives will corrupt checkpoints, repeat acknowledgements, reorder
steps, change provider identity, exhaust retry/deadline limits, fail during restore,
and attempt publication before checkpoint commit.

## Claim boundary

Passing will prove finite offline recovery for the tested provider and failure
schedule. It will not establish arbitrary-provider recoverability, distributed
exactly-once semantics, production availability, hard real-time behavior, semantic
physical correctness, safety, deployment approval, or execution authority.
