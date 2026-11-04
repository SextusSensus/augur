# Round 435 preregistration: distributionally robust candidate-risk context

## Objective

Bind one physical candidate and its comparison semantics to the ambiguity-aware evidence
introduced in Rounds 431-434: ABI v96 robust expected terminal loss, ABI v97 robust chance
bounds, ABI v98 robust terminal-loss CVaR, and the canonical physical scenario tree.

## Required consistency

The context must prove that all robust certificates share the same ambiguity, outcomes,
measure, tree, leaf count, and probability denominator. It must derive candidate,
embodiment, action-space, and clock identities from the canonical physical tree, while
objective and constraint-semantics identities remain explicit nonzero inputs.

The context will expose:

- robust terminal expected-loss interval from ABI v96 quantity 6;
- robust terminal CVaR interval and confidence from ABI v98;
- robust possible/certain chance intervals for all six quantities from ABI v97;
- content identities for every parent certificate and the physical tree.

## Preregistered gates

1. reproduce every derived physical and robust field exactly;
2. prove deterministic content identity under repeated construction;
3. reject mixed ambiguity/outcome/measure/tree chains, mismatched confidence or
   denominators, stale identities, zero/equal semantics, and abstaining physical parents
   atomically;
4. preserve exact chance numerators without converting them through floating point;
5. expose deterministic C17 ABI v99 and package metadata;
6. retain no comparison, ranking, policy, runtime, hardware, safety, action-selection,
   or execution authority.

## Claim boundary

Passing will establish a complete ambiguity-aware evidence context for one supplied
candidate. It will not compare candidates, establish empirical calibration, choose an
action, train a policy, or authorize hardware execution.
