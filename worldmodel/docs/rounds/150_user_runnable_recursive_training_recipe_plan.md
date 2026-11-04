# Round 150 Plan: User-Runnable Recursive Training Recipe

Date: 2026-08-10  
Status: infrastructure plan; no training authorized in this round

## Purpose

Package the accepted observational source transitions and Round 149
model-visited interventions behind one declarative recipe so a downstream user
can train a repaired recursive model without editing model, mathematical,
training-loop, calibration, evaluation, or packaging source code.

## Infrastructure to build before any run

1. A versioned recipe declaring compatible schemas and exact input hashes.
2. A dataset view that joins Round 144 observational fit transitions with Round
   149 interventions while keeping Round 145 calibration anchors untouched.
3. Source-fit-only candidate weighting and hyperparameter selection.
4. Separate displacement, velocity, contact-occurrence, and conditional-impulse
   objectives with the existing reflection and noninteraction constraints.
5. Frozen one-step and recursive baselines.
6. Calibration performed only after fitting, using the unchanged Round 145
   calibration role.
7. A safe JSON checkpoint, resolved run configuration, data lineage, evaluation
   report, failure report, and model card.
8. Refusal gates for incorrect hashes, calibration leakage, opened Round 147 or
   Round 148 targets, reserved future mechanisms, incompatible units, and
   unsupported action/state schemas.

## User contract

The user supplies or selects:

- a compatible canonical dataset,
- an embodiment/action adapter,
- a supported compute profile,
- an output directory.

The platform owns:

- feature construction and dimensional semantics,
- physics constraints and symmetry handling,
- losses, candidate weighting, optimization, checkpointing, and recovery,
- split isolation and uncertainty calibration,
- baselines, recursive evaluation, acceptance gates, and package generation.

The intended command shape is:

```text
python train.py --project <resolved-project.json>
```

This command shape already exists for the narrow Round 12 recipe. Round 150
extends the same configuration-driven principle to the current recursive
physical-transition substrate; it must not introduce a second hidden training
path.

## Frozen isolation

- No training is executed while constructing or auditing this recipe.
- Round 147 targets and Round 148 per-program outcomes are forbidden.
- Round 145 calibration anchors may not influence parameter fitting, weighting,
  early stopping, or candidate selection.
- Future mechanisms `{0.1675, 0.1975, 0.2175, 0.2375}` remain ungenerated and
  unread until a later sealed evaluation.
- A completed training run is not automatically simulation-eligible or
  hardware-approved.

## Acceptance bar for the infrastructure claim

The recipe infrastructure passes only if two fresh relocated runs over a small
fixture resolve to identical configurations and artifacts, malformed/leaky
projects are refused, and a non-implementer can launch the supported workflow
without modifying source. Full-scale fitting and scientific model acceptance
are separate later activities that may be performed by downstream users.

