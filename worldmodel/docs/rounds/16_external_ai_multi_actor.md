# Round 16 External AI And Multi-Actor Integration

Date: 2026-08-09

## Decision

Round result: **6/6 PASS**  
Accepted boundary: **process-external advisory consequence queries and
revisioned shared-state coordination in controlled structured benchmarks**  
Frontier comparable: **no**  
Project completion: **false**

## External Consequence Interface

`worldmodel-reasoning-jsonl/1.0` runs in a separate process and delegates model
loading, package verification, prediction, and safety checks to the already
verified independent runtime. The external client imports no dynamics or
planning implementation. It submits state, goal, embodiment, environment, and
three to 32 candidate actions, then receives predicted controlled position,
goal distance, action cost, safety disposition, score, and reasons.

The interface is explicitly advisory, reports `hardware_eligible: false`, does
not select or execute an action inside the runtime, and records a hash-chained
audit trace. Exact request fields and protocol versions are enforced.

## Consequence-Selection Experiment

Twenty-four seeded one-step tasks alternate reach and push. They vary position,
direction, goal distance, and contact effect while holding the target-heavy
embodiment descriptor fixed. Every trial supplies the same six actions to both
conditions: four bounded forward speeds, one perpendicular action, and one
unsafe fast action.

The external client selects the minimum safe world-model score. The baseline
selects using analytical unit-gain kinematics with the same goal-distance and
action-cost objective. Neither receives the hidden outcome. Evaluation uses the
actual declared target-heavy gain and contact efficiency rather than either
condition's prediction.

| Metric | External consequence client | Analytical heuristic |
| --- | ---: | ---: |
| mean actual next-state goal distance | **0.007321 m** | 0.019425 m |
| ratio | **0.3769** | 1.0 |
| unsafe actions selected | **0/24** | 0/24 |

Mean backend evaluation latency is approximately 0.05 ms on this machine.
Candidate records reproduce exactly; wall-clock latency is correctly excluded
from exact-replay equality. The audit hash chain verifies.

This benchmark specifically rewards knowledge of embodiment gain and contact
response. It is not evidence for arbitrary high-level AI planning, language
reasoning, long-horizon planning, or broad causal discovery.

## Revisioned Shared-State Experiment

Twenty-four three-actor episodes contain inspection, transport, stabilization,
and verification dependencies plus two exclusive resources. Actor costs and
uncertainty confidence vary deterministically. Twelve episodes remove the
active mover after 0.2-0.6 progress.

Both shared and private conditions receive identical actors, work graphs,
resources, failures, and eventual conflict resolution. The shared condition
uses the existing collaboration coordinator plus an optimistic revision store
covering belief revision, dependencies, progress, ownership, availability,
safety, handoffs, and uncertainty. The private condition issues simultaneous
proposals from stale local views, then resolves conflicts and continues. It is
therefore capable of completing the task, but pays for fragmented state.

| Metric | Revisioned shared state | Stale private state |
| --- | ---: | ---: |
| completed episodes | 24/24 | 24/24 |
| Wilson 95% interval | [86.20%, 100%] | [86.20%, 100%] |
| executed/proposed conflicts requiring reconciliation | **0** | 36 |
| lost-progress rework | **0.0** | 4.6 |
| unsafe assignments | **0** | 0 |

All 12 failure handoffs preserve progress, uncertainty, remaining constraints,
and resource ownership; the Wilson 95% interval is [75.75%, 100%]. Every event
chain replays exactly. Tests reject stale revisions, unauthorized actors,
ownership changes outside a handoff, too-few consequence candidates, and
unknown protocol fields.

## Critic And Claim Boundary

The conflict and rework gains follow directly from centralized revision and
exclusive-resource arbitration. The task graphs share one four-stage template,
although costs, uncertainty, failures, progress, and identifiers vary. Network
partition, concurrency races, malicious actors, asynchronous clocks, large
teams, different graph families, and physical multi-robot execution are not
tested. The coordinator is engineered and deterministic; no collaboration
policy is learned.

Accepted: an external structured client can use verified world-model
consequences to improve one-step physical decisions, and revisioned shared state
reduces conflicts and rework relative to stale private views in the declared
controlled benchmark.

Not accepted: learned collaboration, general multi-agent intelligence,
distributed consensus, long-horizon external planning, raw-sensor integration,
physical deployment, production networking, or frontier comparison.

Five critical gaps remain:

1. real robot or hardware-in-the-loop evidence;
2. force, collision, and human-proximity safety;
3. external dataset conversion and an independent no-code user pilot;
4. broad learned collaboration across diverse graphs and actors;
5. matched frontier benchmark comparison.

## Artifacts

- `configs/round16_integration.json`: frozen protocol and gates.
- `runtime/reasoning_service.py`: external advisory service.
- `runtime/independent_runtime.py`: shared verified candidate evaluator.
- `src/integration.py`: client, trace verification, and revision store.
- `experiments/16_external_ai_multi_actor_harness.py`: six-case Gauntlet.
- `data/round-16-external-ai-multi-actor.json`: per-query and per-episode data.

## Next Direction

The next software research slice should broaden collaboration rather than
repeat this template: multiple graph families, partial observability, learned
role or handoff decisions, asynchronous events, and strong engineered
baselines. Round 13B physical evidence still requires an actual HIL or robot
target and independent safety ownership.
