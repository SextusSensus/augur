# Round 122 Plan: Friction Control Failure Audit

Date preregistered: 2026-08-09  
Status: **frozen before record-level inspection**

## Question

Why does the Round 121 calibrated controller beat the fixed policy on source
and held-out velocity but lose on held-out friction and joint transfer?

## Protocol

Perform no simulation, training, selection, or threshold change. Load only the
immutable Round 121 episode records. Pair calibrated and fixed episodes by
partition, context, and goal. Reconcile paired means with the published
aggregate costs, then report cost difference and win rate by:

- partition;
- friction;
- goal;
- initial velocity;
- friction and goal jointly.

For calibrated episodes, report number of replans, unique selected programs,
program-switch count, first selected program, and executed-action diversity.
Compare these values between calibrated wins and losses against fixed.

## Interpretation rule

- If losses concentrate by friction while calibrated cost remains stable and
  fixed cost improves sharply, prioritize a matched same-model fixed-versus-
  replanning intervention.
- If calibrated cost itself degrades in the losing strata, prioritize
  friction-conditioned prediction or authority diagnostics.
- If losses concentrate with high switching, test commitment or hysteresis
  using source-only selection.
- Otherwise, record the unresolved interaction and design a matched causal
  intervention without changing the Round 121 result.

Passing this diagnostic means exact accounting and reproducible localization,
not controller authority.
