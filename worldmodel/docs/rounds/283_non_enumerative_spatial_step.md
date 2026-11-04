# Round 283: non-enumerative spatial contact step

## Result

**FAIL — 9/10 sealed gates. Spatial production acceptance is withheld.**

The spatial implementation assembles free rigid-body dynamics, contact
Jacobians, transported elastoplastic history, and the non-enumerative operator;
it reconstructs body state only under the declared `2e-7` certificate tolerance.

## Positive evidence

- Small overlap: `98/100` certify under both solvers.
- Maximum bounded-reference velocity / impulse difference:
  `1.50e-7 / 2.15e-7`.
- Large systems: 8 contacts `9/10`; 12, 16, and 24 contacts each `10/10`.
- Maximum operator residual / penetration / cone / momentum:
  `1.40e-7 / 9.98e-16 / 4.07e-12 / 2.26e-15`.
- Negative dissipation: zero; energy-identity residual: `1.17e-7`.
- Contact/world errors: `3.15e-9 / 2.25e-10`.
- Twelve deliberately under-budgeted problems safely abstain.

## Failed gate

The passivity gate requires maximum positive combined energy to equal exact
floating-point zero, while the solver's preregistered acceptance contract uses
`2e-7`. The observed maximum is `5.16e-10`, 387 times smaller than that tolerance,
with zero negative constitutive dissipation and an in-tolerance energy identity.

This is the same category of evidence-rule mismatch exposed in Round 276. The
negative result remains immutable. A subsequent unchanged-solver round must
apply the declared tolerance and independently replay fresh evidence.

## Boundary

No spatial routing or production promotion follows from this round. The code is
fail-closed and nongranting, but accepted status awaits the tolerance-consistent
replay and explicit routing policy.
