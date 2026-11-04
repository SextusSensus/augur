# Round 280 preregistration: multicontact block-regime seeds

## Question

Can repeated conditional exact one-contact solves produce useful starting points
for the coupled multicontact joint solver without pretending that block sweeps
are a globally complete contact solution?

## Method

For a fixed normal active mask, hold every other contact's normal impulse and
elastic displacement fixed. Their cross-mobility contributions become affine
offsets in one contact's local problem. Solve that conditional problem with the
complete Round 278 regime audit, choose a solution compatible with the fixed
normal mask, and sweep contacts in deterministic orders until the seed change is
small or a fixed sweep budget expires.

Forward and reverse contact orders are both supplied as nonlinear starts. The
global joint residual and all existing production certificates remain the only
state acceptance rule. The feature is opt-in during this exploratory round.

## Falsifiers and evidence

- Conditional local solutions do not reduce global residuals over ordinary
  starts.
- The method loses a baseline-certified multicontact state.
- It returns a state that fails gap, cone, complementarity, dissipation, energy,
  or identity bounds.
- Reversing input contact order changes physical results beyond tolerance.
- The method's computation or claims imply exhaustive multicontact completeness.

The sealed harness will replay prior-style populations, target baseline
abstentions, measure residual/convergence behavior, test contact permutation,
and retain fail-closed authority. A negative result will be preserved rather
than hidden.
