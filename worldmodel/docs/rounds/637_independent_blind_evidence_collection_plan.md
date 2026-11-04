# Round 637 Independent Blind Evidence Collection Plan

Status: preregistered before implementation  
Date: 2026-08-18  
Repository training execution: forbidden  
Repository hardware dispatch: forbidden  
Physical execution authority: false

## Scientific question

Can an evaluator, rather than a model vendor, define and authenticate the cases used
to measure a submitted reasoning checkpoint, hide targets until predictions are
committed, preserve immutable calibration/test and physical-trial lineage, and issue
an independently recomputed report without source edits or self-awarded authority?

Round 636 validates evidence a company already possesses. Round 637 adds the missing
collection boundary that makes case selection, target access, prediction replacement,
and post-hoc threshold changes auditable. Internal fixtures prove the protocol only;
they are not external scientific, training, hardware, braking, or certification data.

## Frozen gates

1. **Evaluator-owned challenge issuance:** an authenticated evaluator freezes complete
   case coverage, target commitments, strata, inputs, checkpoint lineage, and expiry
   while keeping target bytes and paths outside the issued package.
2. **Blind prediction commitment:** a company submission binds exactly one prediction
   per issued case before any target opening and rejects replacement or omission.
3. **Controlled target opening:** the evaluator opens only the committed challenge,
   verifies every target commitment, and records an immutable opening receipt.
4. **Independent metric recomputation:** state, event, constraint, counterfactual, and
   long-horizon metrics are derived from opened targets and committed predictions.
5. **Calibration/test lifecycle:** calibration may set declared statistical objects;
   test remains single-use and cannot tune models, thresholds, or policies.
6. **Physical-trial challenge schedule:** simulator/hardware and stop/braking cases are
   evaluator-selected, preregistered, randomized, and bound to independent recorders.
7. **Recorder and clock provenance:** trial traces bind devices, clocks, frames, units,
   calibration, action receipts, resets, and raw immutable logs.
8. **Independent evidence verdict:** an external evaluator joins the learned, physical,
   and safety evidence without granting deployment or actuation authority.
9. **No-code collection workflow:** one configuration issues, commits, opens, evaluates,
   packages, and reports gaps without mathematical or source edits.
10. **Packaging and regression:** exact focused identities, installed parity, strict
    builds, sealed Round 636 preservation, and complete regression pass.

## Claim boundary

Passing proves an independent blind-evidence collection implementation. Repository
fixtures and synthetic probes never count as actual external evaluation, trained-model
quality, real hardware, physical braking, safety certification, deployment approval,
or permission to actuate.
