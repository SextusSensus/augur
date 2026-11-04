# Round 590 force-aware attachment proposal gate: plan

Status: preregistered

## Objective

Insert Round 589 grasp stability between an observed close state and any attachment
transition. Bind fresh observation, close action, contact evidence, object/robot IDs,
time, proximity, commanded per-contact force limit, force closure, and declared
external-wrench resistance. Propose attachment only when all agree.

## Observation boundary

The proposal must never commit memory. A later, time-increasing observation bound to
the close action either confirms attachment, records a missed close and retry, or
quarantines an attachment observed after a rejected proposal.

## Gates and claims

Stable tetrahedral contact proposes and accepts only after fresh confirmation.
Low-friction, weak-force, excessive-distance, stale evidence, force-limit mismatch,
missed close, forged attachment, identity mismatch, and malformed inputs fail or
remain unattached. Rigidly rotated contact evidence preserves the decision.

This is a proposal/reconciliation gate, not command execution, tactile estimation,
dynamic stability, collision checking, hardware grasping, or safety approval.
