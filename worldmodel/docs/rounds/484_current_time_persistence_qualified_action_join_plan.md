# Round 484 preregistration: current-time persistence-qualified action join

## Objective

Join an admitted ABI v147 persistence-qualified action proposal with an ABI v126 exact
current-time freshness certificate. Ensure that freshness applies to the same action,
state, embodiment, action space, and clock context before producing a current proposal.

## Preregistered gates

1. independently validate and content-bind the ABI v147 action/evidence join and its
   paired summary;
2. independently validate and content-bind the ABI v126 exact current-time freshness
   certificate and its paired summary;
3. require identical candidate, embodiment, action-space, live-state, control-mode,
   channel, axis, unit, and proposed-value fields across both certificates;
4. require the ABI v126 clock-domain identity to equal ABI v147's recovered physical
   evidence clock domain;
5. require exact age verification, matching clock domains, and a current—not expired
   or abstained—freshness result;
6. preserve current tick, live sample tick, exact rational age, maximum-age policy,
   clock-scale identity, persistence threshold, and all upstream content identities;
7. return a current proposal only when action, context, persistence, and freshness all
   agree; otherwise return distinct accepted abstentions for upstream action
   abstention, clock mismatch, expiration, or freshness unavailability;
8. preserve typed action channels and bounds without granting permission to transmit
   them to a controller;
9. reject crossed candidates, altered ages, mismatched summaries, nonfinite or changed
   action values, hidden channels, reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v148 while denying observation authenticity,
    oscillator truth, minimax optimality, safety, controller authority, hardware
    approval, and execution authority.

## Claim boundary

Passing will mean the evidence-qualified proposal is current under one declared exact
age policy and supplied clock observation. It will not prove the clock or observation
is physically truthful, nor that the action is safe or minimax-optimal.
