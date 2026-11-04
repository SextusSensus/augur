# Round 149 Plan: Source On-Policy State-Intervention Acquisition

Date: 2026-08-09  
Status: preregistered before implementation

## Objective

Acquire authoritative one-step physics at states actually visited by the frozen
model's recursive source rollouts, without training on the opened Round 147
off-grid targets. This directly addresses the self-conditioned distribution
shift identified by Round 148.

## Frozen source scope

- Use only the 9,720 Round 145 fit-role programs from the reproduced Round 144
  source population and the unchanged Round 146 checkpoint.
- Recursively predict each source program from its initial state.
- At predicted states before steps `1..9`, independently initialize the matching
  simulator mechanism, solver, robot pose, object pose, and object velocity;
  execute only the current action for `0.2 s` and record the dimensioned result.
- Preserve predicted prior-contact and prior-impulse history as causal model
  inputs, but do not encode them as unobserved simulator state.
- Expected acquisition: `9,720 × 9 = 87,480` independent one-step interventions,
  paired with their predicted input states and source provenance.

## Isolation

- Round 147 population targets and Round 148 per-program outcomes are forbidden.
  Only their immutable evidence hashes and the aggregate diagnosis may be read.
- Calibration-role anchors remain absent from parameter acquisition.
- Reserve new mechanism values `{0.1675,0.1975,0.2175,0.2375}` for a later
  repaired-model test; do not generate them in this round.
- Round 149 acquires and audits data only. It does not retrain or select a model.

## Frozen gates

- exact Round 144 population, Round 145 manifest, Round 146 checkpoint, and
  Round 148 evidence lineage;
- exactly 87,480 authorized fit-role state interventions with no calibration or
  opened-transfer target contamination;
- all predicted branch states finite and inside declared workspace/speed bounds;
- all effective intervention initializations acknowledged with zero prebranch
  physics steps;
- complete dimensioned pre/action/post/contact records and causal history;
- exact structural reflection pairing and reported realized physical asymmetry;
- exact independent byte reproduction of the full intervention population;
- zero model training, calibration, goal, controller, or reserved-friction reads;
- immutable upstream model and evidence.

Passing Round 149 authorizes a source on-policy intervention dataset only.
Round 150 must preregister how observational and intervention transitions are
weighted, retrain without opened-transfer data, and evaluate on disjoint source
calibration before any new sealed transfer population is generated.

