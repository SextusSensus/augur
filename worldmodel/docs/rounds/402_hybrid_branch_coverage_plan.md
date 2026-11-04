# Round 402 preregistration: finite hybrid branch coverage

## Objective

Validate a bounded set of alternative outgoing ABI v64 transitions from one source-mode
certificate so environmental and contact uncertainty is represented as explicit physical
branching rather than an unjustified single predicted future.

## Mathematical contract

Let `X` be a declared bounded event-state domain and let `G_j` be the supplied guard set
for outgoing branch `j`. Require a finite branch family with one common source certificate
and check the declared set relation

`X subseteq union_j G_j`.

Guard overlap is not silently resolved. If `G_j intersect G_k` is nonempty, the receipt
must expose the overlap policy and retain every simultaneously possible target branch.
Each retained transition must independently pass ABI v64, so downstream reasoning must
be safe for the set of possible successors rather than only a selected successor.

## Gates

1. replay and byte-bind every ABI v64 outgoing transition;
2. require byte-identical source local certificates and common source mode, event sample,
   clock, state, embodiment, candidate, and action-space identities;
3. bind branch-family ID/revision, guard-domain evidence, provenance, and finite count;
4. verify finite interval guard coverage of the declared event-state domain;
5. classify disjoint, overlapping, and uncovered guard regions explicitly;
6. retain all feasible branches in overlap regions and forbid implicit tie-breaking;
7. abstain when any uncovered region can be reached or a required branch abstains;
8. reject missing, duplicate, malformed, stale, target-ambiguous, or identity-mismatched
   branch evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose finite interval geometry, supplied-mode, event-truth, correlation, and
    hybrid-completeness limits.

## Claim boundary

Passing will establish coverage relative only to a supplied bounded event-state domain and
a supplied finite transition family. It will not discover unknown modes or guards, prove
global mode completeness, estimate transition probabilities, choose a branch, approve
hardware, deliver commands, or authorize execution.

