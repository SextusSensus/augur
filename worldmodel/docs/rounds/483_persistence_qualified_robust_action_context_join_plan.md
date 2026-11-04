# Round 483 preregistration: persistence-qualified robust-action context join

## Objective

Join a validated robust typed action proposal to reconstructed persistent physical
evidence. Admit the proposal only when embodiment and action-space identities match
and every physical regime is qualified at one explicitly declared persistence
threshold.

## Preregistered gates

1. independently validate and content-bind the ABI v146 physical-context
   reconstruction and its paired summary;
2. independently validate and content-bind the ABI v105 robust typed action proposal
   and its paired summary, including active and hidden channel storage;
3. require exact equality of nonzero embodiment and action-space identities between
   the action proposal and reconstructed evidence context;
4. require a caller-declared persistence threshold to occur exactly once in ABI
   v146's retained ordered threshold vector;
5. require collection qualification and every regime's qualification at that exact
   threshold index, rejecting inconsistent matrix summaries;
6. return a deterministic admitted proposal only when both context and persistence
   gates pass; otherwise return an accepted abstention with a distinct reason for
   context mismatch, insufficient persistence, or unavailable action proposal;
7. preserve the typed action's candidate, context, live-state, schema, channel, unit,
   value, and bound fields without modification when admitted;
8. preserve the evidence context, selected threshold, sensitivity identity, and all
   action/evidence content identities in the joined certificate;
9. reject altered certificates, mismatched summaries, duplicate or hidden threshold
   entries, inconsistent regime matrices, nonfinite action values, nonzero reserved
   fields, and aliases atomically;
10. expose deterministic C17 ABI v147 while denying clock compatibility, current
    freshness, minimax optimality, controller authority, safety, hardware approval,
    and execution authority.

## Claim boundary

Passing will establish identity-level action/evidence context agreement and finite
observed persistence at one declared threshold. It will remain a non-executing
proposal and will not prove that the action is currently safe or minimax-optimal.
