# Round 528 preregistration: multi-failure recovery epochs and circuit reset

## Objective

Extend ABI v191 from one crash to a presealed multi-boundary failure schedule and
establish when an open circuit may enter a new recovery epoch without reusing stale
checkpoints, requests, or publication authority.

## Preregistered gates

1. bind ABI v191 evidence, event history, fault schedule, reset policy, epoch authority,
   supervisor, toolchain, clock, and OS policy;
2. inject failure before first commit, after first commit, during restore, replay,
   terminal checkpoint export, and shutdown;
3. never publish before commit or more outputs than distinctly committed steps;
4. terminate and reap before every restart;
5. enforce per-epoch and lifetime attempt, replay, backoff, and deadline budgets;
6. open the circuit after exhaustion and reject further same-epoch work;
7. require authenticated reset and a strictly increasing epoch before one half-open probe;
8. reject checkpoint/request reuse across epochs, providers, sessions, or schedules;
9. close the circuit only after half-open checkpoint commit and transcript equivalence;
10. prove no duplicate commit/publication, skipped step, or reordered step;
11. produce deterministic semantic receipts for equivalent fault schedules; and
12. retain all network, device, actuator, controller, hardware, safety, deployment,
    policy, and execution prohibitions.

## Controls

Positives cover each boundary and one bounded two-failure history. Negatives attempt
same-epoch reset, rollback, stale/future checkpoint reuse, provider substitution,
repeated half-open probes, duplicate commit acknowledgement, pre-commit publication,
and exhausted lifetime budgets.

## Claim boundary

Passing will prove bounded offline epoch behavior only for tested finite schedules—not
arbitrary crash consistency, consensus, production availability, physical correctness,
hard real-time guarantees, safety, deployment approval, or execution authority.
