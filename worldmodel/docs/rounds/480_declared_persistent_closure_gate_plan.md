# Round 480 preregistration: declared persistent-closure gate

## Objective

Apply a caller-declared persistence policy to a validated ABI v143 trajectory audit.
Distinguish a one-cycle qualification from an observed, uninterrupted qualified
suffix of sufficient length without converting past persistence into a claim about
future stability.

## Preregistered gates

1. independently validate and content-bind the complete ABI v143 multicycle audit;
2. content-bind an immutable persistence policy with a minimum qualified-suffix
   length between two and eight supplied cycles;
3. require the policy threshold not to exceed the audited cycle count;
4. compute the latest uninterrupted qualified suffix directly from every stored
   qualification trace rather than trusting a supplied summary;
5. qualify a regime only when its latest state is qualified, its uninterrupted suffix
   meets the declared threshold, and its trace contains no reopening;
6. distinguish never-qualified, qualified-too-recently, reopened, regressed,
   oscillating, and persistently-qualified abstention reasons deterministically;
7. expose collection qualification only when every declared regime satisfies the
   same persistence policy, while preserving each per-regime result;
8. bind the exact source trajectory, policy identity, threshold, cycle count, and
   regime-key set into the output certificate;
9. reject altered trajectories, mismatched summaries, impossible thresholds, hidden
   cycles or regimes, policy drift, nonzero reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v144 while denying convergence, permanent future
    closure, causal improvement, independence, representativeness, generalization,
    model adequacy, safety, hardware approval, collection authority, and execution
    authority.

## Claim boundary

Passing will mean only that the supplied finite history ends with an uninterrupted
qualified suffix meeting a declared threshold. It will not prove that qualification
will persist for the next observation or under deployment shift.
