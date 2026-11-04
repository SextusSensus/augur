# Round 636 External Training and Hardware Evidence Qualification Plan

Status: preregistered before implementation  
Date: 2026-08-18  
Repository training execution: forbidden  
Repository hardware dispatch: forbidden  
Physical execution authority: false

## Scientific question

Can a company train the nonvisual reasoning core and collect simulator, robot, and
safety evidence outside this repository, then submit immutable artifacts that are
independently checked for identity, split isolation, calibration, paired physical
traces, and stop performance without editing the core mathematics or trusting a
self-asserted readiness flag?

This round builds the qualification path. It does not create trained weights, perform
real-robot experiments, certify functional safety, or authorize deployment.

## Frozen gates

1. **External run submission intake:** a signed manifest binds company, model,
   checkpoint, dataset, recipe, software, embodiment, evidence roles, and authority;
   missing artifacts and self-promotion claims fail closed.
2. **Checkpoint and training lineage:** SafeTensors, normalization, optimizer/run
   history, recipe, data, step count, and parent lineage are independently receipted;
   initialized fixtures cannot masquerade as trained checkpoints.
3. **Held-out role isolation:** train, validation, calibration, test, and hardware
   roles remain disjoint by episode, environment, session, intervention, and source.
4. **Held-out dynamics evaluation:** preregistered state, event, constraint,
   counterfactual, and long-horizon metrics are recomputed from target-hidden reports.
5. **Calibration and support evidence:** epistemic, aleatoric, conformal coverage,
   reliability, shift, support, and constraint-risk evidence is recomputed by stratum.
6. **Paired simulator/hardware traces:** time/frame/unit/action/state aligned traces
   quantify simulator-to-hardware residuals without treating simulator success as
   hardware evidence.
7. **Independent stop/braking evidence:** stale, communication, sensor, obstacle,
   human, limit, drive, protective-stop, and emergency-stop cases report latency,
   distance, residual energy, and latch/reset behavior from an independent recorder.
8. **Qualification verdict:** a model-external evaluator can reject, request more
   evidence, qualify simulation-only use, or recommend hardware review; it cannot
   issue deployment or actuation authority.
9. **No-code company workflow:** one configuration validates, packages, submits, and
   reports gaps for external evidence without source or mathematical edits.
10. **Packaging and regression:** focused identities, installed parity, strict builds,
    sealed Round 635 preservation, and the complete registered suite pass.

## Claim boundary

Passing proves a self-service evidence qualification implementation. Only authentic
external training and physical measurements can close their corresponding product
gaps. Configuration fixtures, synthetic attacks, simulator traces, and initialized
weights never count as trained-model, hardware, braking, or functional-safety proof.
