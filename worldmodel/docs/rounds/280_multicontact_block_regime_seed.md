# Round 280: multicontact block-regime seeds

## Result

**PASS — 10/10 sealed gates.**

An opt-in multicontact seed constructor repeatedly solves each contact's
conditional problem with the complete Round 278 algebra while holding cross
contact contributions fixed. Forward and reverse sweeps provide candidates to
the unchanged global nonlinear solve and certificate stack.

## Evidence

- Population: 300 random two/three-contact systems.
- Baseline certified: `294/300`.
- Block-regime assisted: `300/300`.
- Search abstentions repaired: six; baseline certifications lost: zero.
- Maximum joint residual / penetration / cone violation:
  `2.08e-15 / 2.97e-17 / 4.62e-13`.
- Positive combined energy and negative dissipation: zero.
- Maximum energy-identity residual: `2.84e-14`.
- Thirty reversed-contact comparisons agree to `3.02e-14`.

## Interpretation

The method exploits the block structure of the contact Delassus operator. Each
local update is exact conditional on the other blocks; repeated sweeps are not a
proof of global convergence, but they produce substantially better starting
points for the globally certified solve.

## Boundary

The policy remains opt-in. The evidence covers two and three contacts under a
mode budget of eight, not large contact networks or guaranteed convergence.
Promotion to a default policy requires broader stress, sweep-budget analysis,
runtime accounting, and preserved one-contact/multicontact regression evidence.
