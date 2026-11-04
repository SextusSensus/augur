# Round 04: Shared Physical and Virtual Transfer

## Acceptance Summary

- **Round:** 04
- **Status:** PASS
- **Date:** 2026-08-08
- **Harness command:** `python worldmodel/experiments/04_transfer_harness.py`
- **Evidence artifact:** `worldmodel/data/round-04-transfer.json`
- **Claim strength:** `measured` for structured adapter equivalence
- **Accepted boundary:** Narrow physical/virtual contract and action transfer

## Capability Target

Map differently shaped physical and virtual environment payloads into one
canonical worldmodel representation, run them through the same reasoning core,
and translate the selected canonical action back into each environment's
request format without changing its meaning.

## Implementation Artifacts

- `worldmodel/src/adapters.py`
- `worldmodel/src/__init__.py`
- `worldmodel/experiments/04_transfer_harness.py`

The implementation adds:

- a versioned structured physical adapter,
- a versioned structured virtual adapter,
- an `AdaptedTaskContext` containing shared `Adapter`, `Observation`, `State`,
  and `Task` contracts,
- explicit millimetre/millisecond to SI conversion,
- explicit virtual-metre/simulation-time mapping,
- source and adapter metadata preservation,
- physical and virtual external action packaging,
- a canonical semantic signature for transfer evaluation.

## Transfer Shape

```text
physical packet (mm, ms) ----\
                              -> canonical contracts -> same core reasoning
virtual snapshot (m, ticks) -/
                                      |
                                      v
                         canonical selected Action
                            /                  \
                  hardware request       virtual command
```

The adapters construct and translate contracts. They do not import or call the
planner, transition model, or constraint evaluator.

## Harness Results

| Check | Result |
| --- | --- |
| physical and virtual inputs use the same four top-level contracts | PASS |
| canonical task semantic fields match | 100% |
| source, environment, time, confidence, original units, and ordering survive | PASS |
| the same reasoning core returns identical candidate results | PASS |
| both environments select the same canonical action | PASS |
| external action requests preserve identical canonical semantics | PASS |
| all nested contracts survive JSON serialization | PASS |
| malformed payloads and untyped actions are rejected | PASS |
| adapter code contains no declared reasoning imports, methods, or calls | PASS |

Seven harness groups passed and none failed. Rounds 01 through 03 remained
green in the final regression.

## Same-Task Result

The physical fixture reports millimetres and milliseconds. The virtual fixture
reports metres, ticks, and step duration. After conversion, both describe:

- the same actor capability,
- the same object state and uncertainty,
- the same goal and tolerance,
- the same forbidden region,
- the same success and safety criteria.

Both receive the same candidate actions and the same `CandidatePlanner`
instance type. Both select `preferred`, with identical dispositions, predicted
goal distances, and scores for all candidates.

## Action Translation Result

The selected canonical displacement is 0.4 m over 1.0 s in the world frame.

Physical request:

```text
displacement_mm = [400.0, 0.0]
duration_ms = 1000.0
```

Virtual request:

```text
delta_m = [0.4, 0.0]
duration_seconds = 1.0
```

Both requests retain an identical `canonical_semantics` record and the same
source action identifier.

## Negative and Boundary Cases

The adapters reject:

- a physical position vector with the wrong length,
- a virtual snapshot with zero step duration,
- confidence outside the probability interval,
- an output action whose displacement and duration are untyped.

The boundary audit parses the adapter source and verifies that it does not
import planning components, define planning/prediction/evaluation methods, or
call the core reasoning methods. This static check is useful but cannot prove
the absence of every possible future semantic shortcut; canonical equivalence
and shared-core tests provide complementary behavioral evidence.

## Critic Review

### What passed

- Adapter-specific schemas and units remain explicit.
- Canonical state and task semantics do not fork by environment.
- One existing reasoning core handles both paths.
- Action translation changes representation and units without changing intent.
- Invalid input is rejected rather than guessed.
- Adapter descriptors explicitly assign reasoning ownership to the core.

### Remaining weaknesses

- Both fixtures are synthetic structured dictionaries.
- The physical path is not connected to hardware, middleware, or live sensors.
- The virtual path is not connected to a simulator runtime.
- There is no camera, tactile, audio, language, or other raw perception.
- Canonical equivalence is tested on one 2D repositioning task.
- Identical canonical states naturally produce identical decisions; this does
  not establish transfer under a simulation-to-reality dynamics gap.
- There is no schema migration, streaming, clock synchronization, retry, or
  command acknowledgement behavior.

## What This Proves

The worldmodel can accept one structured physical representation and one
structured virtual representation through separate adapters while preserving a
single canonical state/action/task identity and using one unchanged reasoning
core.

## What This Does Not Prove

Round 04 does not prove:

- real robot readiness,
- live simulator integration,
- robust sim-to-real transfer,
- arbitrary schema compatibility,
- cross-embodiment generalization,
- perception capability,
- learned adaptation,
- collaboration or frontier comparability.

## Next Required Proof

Round 05 must represent multiple actors with distinct capabilities, detect
dependencies and resource conflicts, preserve handoff state, and revise the
shared task plan after an actor becomes unavailable.

