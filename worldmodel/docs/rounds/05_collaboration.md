# Round 05: Shared Task Understanding for Multiple Actors

## Acceptance Summary

- **Round:** 05
- **Status:** PASS
- **Date:** 2026-08-08
- **Harness command:** `python worldmodel/experiments/05_collaboration_harness.py`
- **Evidence artifact:** `worldmodel/data/round-05-collaboration.json`
- **Claim strength:** `measured` in a narrow shared-work scenario
- **Accepted boundary:** Explicit multi-actor assignment, conflict, and handoff reasoning

## Capability Target

Maintain one shared task state containing multiple actors, capability limits,
availability, dependency-ordered work, exclusive resources, uncertainty,
progress, and handoffs; revise assignment when an actor becomes unavailable or
mark the work blocked when no replacement exists.

## Implementation Artifacts

- `worldmodel/src/collaboration.py`
- `worldmodel/src/__init__.py`
- `worldmodel/experiments/05_collaboration_harness.py`

The implementation adds:

- validated `WorkItem` contracts and acyclic dependency graphs,
- actor assignments with explicit rationale,
- capability, availability, safety, actor, and resource conflicts,
- exclusive resource ownership and sequential ownership transfer,
- handoffs preserving task state,
- shared and work-specific uncertainty,
- normalized shared progress,
- capability- and cost-aware deterministic assignment,
- blocked status when no safe capable replacement exists.

## Shared Scenario

Three robots collaborate on four dependent work items:

```text
inspect payload
       |
       +--> move payload ---------+
       |                          |
       +--> stabilize payload ----+--> verify placement
```

- `inspector` can inspect and verify.
- `mover` can transport and has the lowest transport assignment cost.
- `backup` can transport and stabilize.
- Movement and stabilization both require exclusive access to the payload.
- Verification requires both movement and stabilization to complete.

No actor has all required capabilities.

## Harness Results

| Check | Result |
| --- | --- |
| multiple actors share one state and work graph | PASS |
| capabilities affect assignment | PASS |
| dependency completion affects readiness | PASS |
| actor and resource conflicts are detected before execution | PASS |
| sequential work transfers resource ownership | PASS |
| actor failure changes the active assignment | PASS |
| handoff preserves progress, uncertainty, constraints, and resources | PASS |
| missing replacement produces blocked status | PASS |
| shared progress reaches explicit completion | PASS |
| cyclic and unknown dependencies are rejected | PASS |
| declared collaboration baselines are measured | PASS |

Seven harness groups passed and none failed. Rounds 01 through 04 remained
green in the final regression.

## Assignment and Dependency Result

Initially, only inspection is ready, so it is assigned to `inspector`. Movement,
stabilization, and verification remain pending.

After inspection completes, movement is assigned to `mover`. Stabilization is
not scheduled simultaneously because both operations require exclusive access
to the payload; this is explicitly recorded as a resource conflict rather than
misreported as a capability failure.

After movement completes, payload ownership transfers and stabilization is
assigned to `backup`. Verification becomes ready only after both branches are
complete and is assigned to `inspector`.

## Handoff Result

The mover becomes unavailable at 45% progress. The coordinator selects the
capable backup and records a handoff containing:

- progress: 0.45,
- the work-specific friction uncertainty,
- the team-shared clearance uncertainty,
- the payload force and target-clearance constraints,
- the payload resource,
- old and new ownership.

Shared progress is identical before and after the handoff. When both mover and
backup are unavailable, the same work becomes `blocked` and retains its current
progress rather than silently restarting or claiming completion.

## Baseline Result

| Baseline | Recorded failure |
| --- | --- |
| all actors interchangeable | two capability violations |
| ignore dependencies | two premature work items |
| ignore resource conflicts | at least one exclusive-resource conflict |
| no handoff state | progress resets from 0.45 to 0.0 |
| shared coordinator | avoids these fixture failures and preserves 0.45 progress |

These results are measured on one constructed work graph and do not establish
general scheduling superiority.

## Critic Review

### What passed

- Actors are not treated as interchangeable.
- Dependencies control readiness.
- Conflicts are detected before proposed simultaneous execution.
- Resource contention and missing capability have distinct explanations.
- Handoffs are state transitions rather than reassignment labels.
- Failure changes the plan or status.
- Shared progress and uncertainty remain in one state.

### Remaining weaknesses

- Assignment is greedy and sequential, not globally optimized.
- Work durations, travel time, energy, communication delay, and stochastic
  failure probability are absent.
- Resources are modeled as exclusive identifiers without capacity or temporal
  reservations.
- Capabilities are exact symbolic labels rather than learned competence
  estimates.
- Actors share memory in-process; there is no distributed state replication,
  consensus, messaging, or network-partition behavior.
- Handoff success is represented, not executed by real systems.
- The fixture has three actors and four work items only.

## What This Proves

The worldmodel can represent a narrow multi-actor task in one shared state,
assign work using capabilities and availability, respect dependencies, detect
actor/resource conflicts, preserve state through handoff, and revise or block
after actor failure.

## What This Does Not Prove

Round 05 does not prove:

- robust multi-robot coordination,
- distributed communication or consensus,
- global scheduling optimality,
- learned team behavior,
- human collaboration,
- live execution or deployment readiness,
- swarm intelligence or frontier collaboration performance.

## Next Required Proof

Round 06 must run a requirement-by-requirement frontier and completion audit.
It must not pass merely because Rounds 01 through 05 pass. Missing learned
dynamics, broader tasks, robustness, live integration, and self-service
training must remain explicit gaps and produce a continued roadmap rather than
a false completion claim.

