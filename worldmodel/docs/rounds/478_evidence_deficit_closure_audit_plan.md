# Round 478 preregistration: evidence-deficit closure audit

## Objective

Compare an ABI v141 deficit manifest with a later ABI v140 gate evaluated under the
same immutable policy. Determine which structural and coverage deficits decreased,
closed, remained unchanged, or regressed, while refusing to infer that the intervening
data or model changes caused the result.

## Preregistered gates

1. independently validate and content-bind the prior ABI v141 manifest and later ABI
   v140 gate certificate;
2. require identical policy content identity and identical evidence-derived regime-key
   set before making per-regime comparisons;
3. pair every prior manifest entry with its exact later regime and separately account
   for regimes that were previously qualified;
4. compare observation, environment, session, platform, acquisition-domain, and
   device/source deficits exactly as decreased, closed, unchanged, or regressed;
5. compare marginal and simultaneous coverage failure flags without inventing numeric
   improvement magnitudes from Boolean threshold results;
6. report a regime as closed only when the later gate qualifies it under the unchanged
   policy;
7. preserve both prior and later certificates, thresholds, rankings, and lineage
   identities without attributing change to a particular intervention;
8. expose collection-level counts for closed, improved-but-open, unchanged, and
   regressed regimes using a frozen deterministic ordering;
9. reject changed policies, missing or new regime keys, crossed identities,
   exploratory promotion, altered prior deficits, hidden tails, reserved fields, and
   aliases atomically;
10. expose deterministic C17 ABI v142 while denying intervention causality,
    independence, representativeness, generalization, future coverage, model adequacy,
    safety, hardware approval, collection authority, and execution authority.

## Claim boundary

Passing will show only how declared deficits changed between two compatible supplied
audits. It will not prove why they changed, whether newly supplied evidence is correct,
or whether the model will generalize to deployment.
