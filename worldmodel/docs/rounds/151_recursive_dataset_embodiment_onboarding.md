# Round 151: Recursive Dataset and Embodiment Onboarding Dry Run

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Outcome

Round 151 adds the compatibility layer between raw canonical conversion and the
Round 150 recursive training recipe. It validates a checksum-bound dataset
manifest, embodiment/controller manifest, and resolved recipe plan, then emits a
deterministic dry-run package. No fitter or model-training engine is imported.

The canonical onboarding identity is `1b30a5431e234644`. Two relocated runs
produce byte-identical packages. Nine compatibility gates cover schemas, units,
coordinate frame, timing, action interface, state interface, physical coverage,
embodiment limits, and adapter separation.

The accepted fixture declares:

- 260,280 total records,
- 184,680 fit records,
- 75,600 disjoint calibration records,
- both contact regimes,
- five action types,
- six mechanism settings,
- recursive depths 1 through 9.

## Compute report

The dry run estimates storage, working memory, batches, optimizer steps, and a
duration range for CPU, single-GPU, and multi-GPU profiles. Every duration is
explicitly labeled `heuristic-not-benchmarked-on-user-hardware`; it is a planning
estimate, not measured performance or a guarantee.

## Refusal evidence

The Gauntlet rejects:

- wrong units, coordinate frames, or control timing,
- incomplete physical fields,
- insufficient action, mechanism, recursive-depth, contact, or provenance
  coverage,
- incompatible action modes and state interfaces,
- dataset position or speed outside embodiment limits,
- adapter-contained planning or world dynamics,
- removal of the independent safety-controller requirement,
- training actions, unknown compute profiles, checksum mismatch, unsafe
  overwrite, and unknown project fields.

## Accepted boundary

Accepted claim: deterministic semantic dataset/embodiment compatibility dry
run.

The fixture is shaped like an external integration but is derived from accepted
project artifacts. This is not yet an independent-company onboarding result.
Declared coverage also depends on trustworthy upstream converter evidence. No
training, evaluation, simulation eligibility, hardware approval, or real-robot
compatibility is claimed.

## Next infrastructure step

Bind the manifest claims to a streaming canonical-record validator and produce
the manifest automatically from user trajectories. This removes reliance on
self-declared coverage while remaining training-free. Then expose the same
validate/resolve/dry-run lifecycle through one guided CLI.

