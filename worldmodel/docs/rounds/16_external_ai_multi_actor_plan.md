# Round 16 External AI And Multi-Actor Integration Plan

Date frozen: 2026-08-09

Status: **pre-registered protocol executed and accepted narrowly with 6/6
checks; see `16_external_ai_multi_actor.md`**

## Question

Can a process-external AI client query the structured world-action core for
action consequences and use those answers to improve a measurable decision?
Can multiple actors using one revisioned shared state coordinate more reliably
than otherwise identical actors using stale private state?

This round integrates the reasoning core with other systems. It does not add
language generation, visual perception, or media generation, and it does not
claim that the external client itself is intelligent.

## Slice A: External Consequence Service

Define `worldmodel-reasoning-jsonl/1.0` with versioned operations:

1. initialize and verify a model package;
2. submit a structured state, goal, embodiment, environment, and at least three
   candidate actions;
3. receive one consequence record per action containing predicted state, goal
   distance, cost, safety disposition, scalar score, and reasons;
4. select a candidate in an external client that imports no project model code;
5. retrieve a hash-chained audit trace and close the session.

The service must reject unknown fields that alter physical meaning, invalid
units or shapes, duplicate action identifiers, non-finite numbers, unsupported
tasks, unsafe actions, protocol mismatch, and unverified packages. A query is
advisory: it cannot directly authorize hardware execution.

### Baseline

Compare the external consequence client with a goal-direction heuristic using
the same state, candidate set, task episodes, action budget, safety envelope,
and stopping rule. The primary metric is next-state goal distance; secondary
metrics are unsafe selections, cumulative action cost, success, and query
latency. The predeclared aggregate goal-distance ratio is at most 0.80, with
zero unsafe selected actions.

## Slice B: Shared Multi-Actor State

Use 24 deterministic-but-seed-varied coordination episodes with three actors,
exclusive resources, dependencies, uncertainty, and a declared safety state.
Half of the episodes introduce an actor failure after partial progress. Both
conditions receive identical actors, work graphs, resources, event order, and
decision opportunities.

The proposed condition receives one revisioned shared state containing:

- the current belief revision,
- work dependencies and progress,
- resource ownership,
- actor capability, availability, and safety,
- uncertainty and remaining constraints,
- handoff history.

The private-state baseline gives each actor its last locally observed revision;
it receives no hidden privileged state and may update only after its own event.
This baseline represents fragmented integration, not a deliberately random or
incapable controller.

### Metrics And Gates

- shared-state completion rate at least 90%;
- shared/private conflict-rate ratio at most 0.50;
- shared/private rework ratio at most 0.75;
- at least 90% of failure handoffs preserve prior progress, uncertainty,
  constraints, and resource ownership;
- zero unsafe assignments executed;
- deterministic exact replay from the event log;
- malformed, stale, conflicting, or unauthorized revisions fail closed.

Results must report every episode, confidence intervals, and any gate that is
met only because a baseline fails catastrophically.

## Causal Claim Boundary

If both slices pass, the supported claim is narrow: the same structured
world-action state can serve an external consequence client and improve
coordination in a controlled multi-actor benchmark. It would not prove learned
social reasoning, general multi-robot intelligence, natural-language planning,
network-fault tolerance, distributed consensus, physical deployment, or
frontier comparability.

The existing Round 05 coordinator is an engineering baseline, not sufficient
evidence for this round. Round 16 requires a process boundary, a genuinely
external client, varied episodes, a private-state comparator, measurable
outcome improvement, negative cases, and audit replay.

## Planned Artifacts

- `src/integration.py`: protocol types, validation, client, and trace verifier.
- `runtime/reasoning_service.py`: process-isolated consequence service.
- `experiments/16_external_ai_multi_actor_harness.py`: frozen Gauntlet.
- `data/round-16-external-ai-multi-actor.json`: per-query and per-episode
  evidence.
- `docs/rounds/16_external_ai_multi_actor.md`: result and critic report.

## Learning Checkpoint Before Implementation

The first implementation decision is whether consequence scoring should call
the already verified independent runtime or share a lower-level package loader.
Reusing the runtime avoids two numerical implementations; extracting a common
verified package engine gives a cleaner service but changes the trusted
boundary. The implementation must preserve exact prediction equivalence either
way and test it directly.
