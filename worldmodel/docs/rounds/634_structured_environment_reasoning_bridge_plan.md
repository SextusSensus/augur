# Round 634 Structured Environment Reasoning Bridge Plan

Status: preregistered before implementation  
Date: 2026-08-18  
Training execution: forbidden  
Raw image/video processing: out of scope  
Physical execution authority: false

## Scientific question

Can modality-independent observations from robot sensors, simulators, external
perception systems, and virtual experiences be transformed into one persistent,
uncertainty-aware body-conditioned state that the Round 631 reasoning core can consume,
without inventing missing facts or granting action authority?

This round closes the integration gap between environment understanding and the model.
It does not build object detectors, image encoders, video generators, or 3D generators.
Those systems may plug in upstream by emitting the structured contract defined here.

## Frozen gates

1. **Structured observation envelope:** typed provider, robot, embodiment, environment,
   session, frame, time, sequence, source, entity, joint, contact, goal, uncertainty,
   unit, and receipt fields validate canonically; ambiguity and replay fail closed.
2. **Frame, unit, and clock canonicalization:** declared transforms, SI conversion, clock
   offset/drift bounds, quaternion normalization, and covariance transport reproduce
   one canonical frame without hidden defaults.
3. **Entity association and explicit missingness:** stable entity identities join only
   under declared evidence; unknown, absent, occluded, stale, and deleted are distinct,
   and capacity overflow or ambiguous association causes abstention.
4. **Uncertainty and occlusion state:** aleatoric covariance, epistemic/source confidence,
   visibility, support, and bounded motion hypotheses persist conservatively through
   occlusion without presenting estimates as observations.
5. **Persistent state reconciliation:** ordered observations update one environment
   snapshot atomically; duplicate, stale, cross-session, cross-embodiment, partial,
   and conflicting updates cannot corrupt the last accepted state.
6. **Body-conditioned graph adapter:** canonical snapshots map exactly to the Round 631
   body/relation/joint/contact/goal tensors and masks with identity, units, analytic
   proposal, and uncertainty lineage preserved.
7. **Reasoning-core inference bridge:** initialized or separately trained SafeTensors
   execute finite non-visual inference over the canonical graph; analytic reduction,
   permutation behavior, abstention, and untrained-status boundaries remain exact.
8. **Counterfactual and action interface:** typed candidate actions produce causal
   rollout requests and scored proposals, never direct torques/velocities/gripper
   dispatch; stale state, unsupported capability, and unsafe uncertainty abstain.
9. **No-code company integration:** JSON configuration binds external field names,
   units, frames, identities, capabilities, and action channels; arm, mobile, simulator,
   and virtual-experience fixtures run without source edits.
10. **Packaging and regression:** focused evidence, installed/source parity, installed
    CLI behavior, predecessor preservation, strict builds, and complete registered
    regression pass before sealing.

## Claim boundary

Passing proves a structured, sensor-agnostic environment-to-reasoning integration
protocol. It does not prove raw perception accuracy, object discovery, learned model
quality, complete environment knowledge, calibrated real-sensor uncertainty, robot
safety, or permission to execute physical actions.
