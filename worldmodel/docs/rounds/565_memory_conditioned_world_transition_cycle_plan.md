# Round 565 memory-conditioned world-transition cycle: plan

Status: preregistered  
Target ABI: v228

## Product gap

ABI v227 maintains a durable structured world from successive validated
observations. ABI v226 predicts action-conditioned alternative next worlds. They are
individually usable, but no portable contract proves that a transition was rooted in
the exact accepted memory certificate presented by an integrator.

## Hypothesis

A provider-neutral composition can bind one accepted ABI v227 memory certificate,
one typed action, one exact horizon, and an analytic/learned/hybrid ABI v226 provider
to causal alternative futures while preserving the epistemic distinction between a
remembered observation anchor and predicted hypotheses.

## Required invariants

1. The exact memory-certificate bytes and its embedded output-world identity are
   checked before prediction.
2. The action and timing must remain compatible with the memory world through ABI
   v226 validation.
3. Analytic and external learned/hybrid providers retain the same alternative
   semantics and probability envelope.
4. Every predicted next world remains a hypothesis. The operation never commits a
   predicted state into durable memory.
5. A later ABI v227 observation update is required to change durable memory.
6. Repetition is byte-deterministic, inputs are immutable, and all failures leave
   both outputs unchanged.
7. Direct or indirect output/input overlap is rejected.

## Falsification scenarios

- An accepted memory state with constant velocity predicts the expected next
  position and is bound by exact certificate/world identities.
- A typed push produces the expected object motion/contact alternative without
  changing the memory certificate.
- Repeated calls are byte-identical.
- Stale memory identity, forged embedded world identity, incompatible timing/action,
  authority-contaminated memory claims, and output aliasing are rejected atomically.

## Explicit non-claims

This round does not perform perception, infer association, select an alternative,
plan toward a goal, authorize a policy or controller, establish probability
calibration, prove prediction accuracy, commit a forecast as observation, certify
safety, approve hardware, deploy a runtime, or authorize execution.

