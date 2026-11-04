# Round 563 unified physical-world transition interface: progress

Status: sealed  
ABI: v226

## Existing records to reuse

The new boundary will not duplicate working contracts:

- `wm_physical_state_snapshot` already represents unit-bearing interval channels for
  robot joints, objects, and contacts with embodiment, action-space, clock, tick,
  live-state, and provenance identities.
- ABI v196 structured observation ingress already distinguishes observed, persisted,
  missing, and conflicting channels and explicitly keeps perception correctness,
  environment completeness, causality, image processing, video processing, and world
  generation unproven.
- `wm_observed_transition_action` already represents commanded, measured, simulated,
  and virtual actions as typed interval coordinates.
- `wm_exact_transition_timing` already supplies rational elapsed-time semantics.
- ABI v128 physical transition samples already bind before/action/after evidence for
  later training and evaluation without asserting causal attribution.
- ABI v198 authenticated live provider inference and the portable provider plugin
  stack already supply an isolated learned-provider execution route.
- The analytic interval-dynamics chain supplies a deterministic reference physics
  implementation and explicit constraint uncertainty.

## Missing records ABI v226 must add

1. A persistent entity record for identity, kind, geometry class, frame, lifecycle,
   observability, and physical-property intervals.
2. A persistent relation record for support, contact, containment, attachment,
   articulation, proximity, and agent/object ownership hypotheses.
3. A complete input-world record combining the existing physical-state snapshot with
   entity and relation graphs under one world-state identity.
4. A transition horizon/query record binding input world, typed action, exact timing,
   requested alternative capacity, provider identity, and causal-intervention mode.
5. Alternative next-world records with normalized probability intervals, explicit
   epistemic and aleatoric uncertainty, and no forced single-future assumption.
6. Causal-effect records distinguishing persistence, motion, relation creation or
   removal, contact change, entity creation/deletion, occlusion, and unresolved change.
7. A provider-neutral result envelope usable by analytic physics, learned prediction,
   or hybrid analytic-plus-residual implementations without changing callers.

## Design invariants

- Pixels, video frames, generated images, meshes, and rendered worlds are not part of
  this ABI. External perception adapters may populate the structured input state.
- Entity IDs persist across alternatives; alternative-local creation uses explicit
  new IDs and provenance.
- Every probability uses lower/nominal/upper bounds. Nominal values must lie inside
  bounds; aggregate lower bounds may not exceed one and aggregate upper bounds may
  not be below one.
- Unchanged entities and relations must be carried forward or explicitly marked
  persisted; absence from an output is never silently interpreted as deletion.
- Unknown physical properties remain intervals or unknown flags, never invented
  point estimates.
- Analytic, learned, and hybrid provider modes share output semantics but publish
  distinct evidence and capability flags.
- Prediction never grants planning, policy, controller, safety, hardware, deployment,
  runtime, or execution authority.

## First reference scenarios

1. Free motion: one object advances under a declared constant-velocity analytic model.
2. Support persistence: a stationary supported object and its support relation persist.
3. Push/contact change: a typed robot action creates contact and changes object motion.
4. Unresolved outcome: two alternatives represent insufficient friction or contact
   knowledge, with bounded probabilities and epistemic uncertainty.

## Implemented boundary

- `native/worldmodel_unified_physical_world_transition.h` freezes the ABI v226
  entity, relation, world, action-horizon request, alternative, effect, provider,
  certificate, and summary layouts.
- `native/worldmodel_unified_physical_world_transition.cpp` validates canonical
  identities and intervals, exact rational timing, probability envelopes, provider
  results, and output aliasing before atomically publishing a result.
- Analytic references implement constant-velocity motion, support persistence, and
  an explicitly requested kinematic push/contact transition.
- Learned and hybrid providers use the same result envelope and can return up to four
  bounded alternative futures without changing caller code.
- Prediction remains proposal-only and grants no perception, calibration, planning,
  controller, safety, hardware, deployment, runtime, or execution authority.

## Verification

- Strict C and C++ layout/behavior targets build under MSVC `/W4 /WX`.
- Free motion advances position from 1 m to 3 m over one exact second.
- Support relations persist across the predicted tick update.
- A 3 m/s one-second push moves the target from 4 m to 7 m and creates a canonical
  contact relation with a causal-effect record.
- A learned-provider fixture returns two alternatives, each with probability interval
  `[0.3, 0.5, 0.7]`; the aggregate envelope contains one while calibration and learned
  generalization remain explicitly unproven.
- Repeated calls are byte-identical. An inconsistent elapsed-time fraction is rejected
  without changing either output.
- Windows Release repository regression: **270/270 tests passed** in 1314.07 seconds.

Machine-readable evidence is in
`data/round-563-unified-physical-world-transition.json`.
