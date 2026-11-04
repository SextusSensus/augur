# Round 284: tolerance-consistent non-enumerative spatial evidence

## Result

**PASS — 10/10 sealed gates. Conditional spatial mechanics accepted.**

The operator and spatial solver hashes are unchanged from Round 283. That round
remains immutable 9/10 negative evidence; this replay applies the declared
`2e-7` certificate tolerance and adds independent fresh populations.

## Evidence

- Fresh small overlap: `50/50` certify under both solvers.
- Velocity / impulse disagreement: `9.47e-9 / 1.67e-8`.
- Fresh large certification at 8/12/16/24 contacts: `5/5, 4/5, 5/5, 5/5`.
- Operator / gap / cone / momentum maxima:
  `4.41e-8 / 3.95e-16 / 1.19e-11 / 2.89e-15`.
- Positive combined energy / negative dissipation / identity residual:
  `3.45e-10 / 0 / 6.88e-8`.

## Acceptance boundary

The non-enumerative spatial mechanics are accepted under explicit conditional
semantics: a certified result may advance the simulated state; an uncertified
result returns no state. This does not yet select when a system should route to
the bounded versus non-enumerative solver, nor establish hardware authority.
