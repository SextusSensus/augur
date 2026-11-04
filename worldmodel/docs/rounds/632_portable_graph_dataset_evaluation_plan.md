# Round 632 Portable Graph Dataset and Evaluation Plan

Status: preregistered before implementation  
Training execution: forbidden in this round  
Physical execution authority: false

## Purpose

Close the data boundary immediately downstream of the sealed Round 631 model. A
robotics company must be able to describe its own non-visual state/action/next-state
episodes through data and configuration, obtain the exact tensors required by the
body-conditioned physics graph, and prepare isolated fit, validation, calibration,
and test artifacts without editing model or mathematical source code.

This round does not train weights and does not evaluate model quality. It builds the
portable dataset, analytic-target, batching, and held-out prediction contracts that a
later explicitly authorized training run will consume.

## Canonical learning object

One transition record is

\[
R_i=(I_i,S_i,A_i,\Delta t_i,F_{\mathrm{phys},i},S_{i+1},Z_{i+1},\rho_i),
\]

where identity \(I_i\) binds a causal group, episode, transition index, embodiment,
capability manifest, session, epoch, frame, and units; \(S_i,A_i\) use the Round 631
scene contract; \(F_{\mathrm{phys},i}\) is the explicit analytic next-body proposal;
\(S_{i+1}\) is the measured next state; \(Z_{i+1}\) contains typed event labels; and
\(\rho_i\) is a canonical receipt over semantic content rather than file location.

No raw image, video, mesh, or generated world is required. Perception systems may
produce the structured state outside this boundary.

## Frozen gates

1. **Transition-record contract:** an exact versioned record binds pre/action/post
   state, analytic proposal, event labels, identity, dimensions, units, and receipt;
   malformed or discontinuous records fail before tensor output.
2. **Configuration-only embodiment mapping:** a company manifest maps typed body,
   relation, joint, contact, goal, and action semantics into the frozen capacities
   without Python edits or silently enabled channels.
3. **Portable JSONL ingestion:** canonical records copy into a self-contained package,
   remain valid after source removal and relocation, and reject byte or semantic
   tampering.
4. **Causal split isolation:** causal group, episode, session, state-receipt, and
   transition lineage cannot cross fit, validation, calibration, or test roles;
   ordering and pre/post continuity are recomputed.
5. **Analytic-target materialization:** every row binds a named, versioned analytic
   provider and finite `[16,13]` proposal; learned targets are exact dimensioned
   residuals/events with masks and quaternion-safe orientation targets.
6. **Graph batch collation:** variable populations collate into the Round 631 fixed
   tensor contract with deterministic masks, indices, targets, identities, and no
   cross-row state leakage.
7. **Training-loss conformance:** the configured model and loss consume a synthetic
   batch in real PyTorch, produce finite forward/backward shapes, and take zero
   optimizer steps while consuming zero user rows.
8. **Held-out prediction/evaluation boundary:** prediction submission is separate
   from metric-only validation/calibration/test opening; test rows cannot enter fit,
   selection, calibration, checkpoint choice, or hyperparameter choice.
9. **No-code onboarding:** one documented CLI workflow validates, packages, inspects,
   and prepares a user-confirmed launch from JSON/JSONL inputs without source edits;
   dry run grants no training or execution authority.
10. **Packaging and regression:** source and installed execution agree; dataset,
    identity, split, analytic-provider, checkpoint, and package tampering fail closed;
    Round 631 and the complete registered suite remain green.

## Claim boundary

Passing proves a usable data and evaluation substrate for the Round 631 architecture.
It does not prove that a model has been trained, that predictions are accurate or
calibrated, that an unseen robot generalizes, or that any proposal may execute on
hardware. Actual training remains 2% until separately authorized evidence exists.

