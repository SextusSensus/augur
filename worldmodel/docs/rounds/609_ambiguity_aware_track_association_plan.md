# Round 609 plan: ambiguity-aware structured track association

Status: active; preregistered before implementation  
Target ABI: v254

## Question

Given persistent predicted tracks and a new set of modality-independent detections,
can the reasoning core construct identity associations from physical consistency while
refusing ambiguous assignments instead of silently swapping object identities?

## Intended mathematics and contract

- Build a gated bipartite track/detection cost matrix from time-aligned position and
  velocity innovations using declared covariance and physical class/size constraints.
- Enumerate bounded one-to-one association hypotheses and compute the best and
  runner-up costs; do not collapse a near tie into a false unique identity.
- Return unique association, ambiguous hypothesis set, unmatched/new detection, or
  impossible assignment with explicit evidence and lineage.
- Feed only unique associations into ABI v253 fusion; preserve alternatives for
  downstream causal branching when identity remains ambiguous.

## Preregistered gates

1. Unique separated tracks associate correctly; crossing symmetric tracks abstain as
   ambiguous; gated-out detections remain unmatched.
2. Global one-to-one assignment beats locally greedy conflicting choices.
3. Track order, detection order, common time translation, and common rigid-frame
   rotation preserve the semantic hypothesis set.
4. Increased uncertainty cannot turn a previously admissible association impossible;
   tighter ambiguity margin cannot create false uniqueness.
5. Identity/frame/unit/epoch mismatch, invalid covariance, capacity, trailing bytes,
   and output aliasing fail atomically.
6. One unique association flows through ABI v253 into a decision-changing v251
   revalidation; an ambiguous association does not authorize fusion or action.
7. Strict build, installed C17 consumer, metadata, header parity, and focused
   predecessor regression pass.

## Claim boundary

This is structured kinematic association, not raw perception, semantic recognition,
learned re-identification, calibrated sensor fusion, human-intent inference, global
multi-scan optimality, safety certification, hardware readiness, or execution.
