# Round 438 preregistration: unique robust proposal receipt

## Objective

Bind one valid ABI v101 robust frontier to a proposal receipt only when its canonical
frontier contains exactly one candidate. Empty or multi-candidate frontiers must
abstain. The receipt identifies the mathematical survivor but grants no action,
runtime, hardware, policy, safety, or execution authority.

## Preregistered gates

1. accept exactly one robustly admissible nondominated candidate and preserve its
   candidate/context identities;
2. abstain on empty and non-unique frontiers without inventing a tie-breaker;
3. bind the full ABI v101 content identity and caller-declared proposal provenance;
4. reject stale, malformed, mixed, noncanonical, nonfinite, hidden-tail, and aliased
   inputs atomically;
5. prove deterministic C17 ABI v102 and installed package metadata;
6. expose explicit false fields for selection, policy, runtime, hardware, safety, and
   execution authority.

## Claim boundary

Passing will establish a content-addressed statement that one candidate uniquely
survived the declared finite robust comparison. It will not validate candidate
generation, empirical coverage, live-state freshness, controller safety, or permission
to send the candidate to a robot.
