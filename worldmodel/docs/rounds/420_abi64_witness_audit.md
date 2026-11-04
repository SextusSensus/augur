# Round 420 ABI v64 witness-sufficiency audit

## Finding

The hybrid mode-reset certificate retains only the three derived reset radii per active
channel. It omits the guard position/rate/force radii, the interval reset matrix, and the
three additive reset residuals used to derive them. Neither the source nor target ABI v63
child can recover those transition-specific witnesses.

Canonical verification therefore cannot recompute guard feasibility, reset propagation,
or target initial-radius continuity from the current receipt.

## Required correction before ABI v84

Retain, in canonical source-channel order:

- guard position, rate, and generalized-force radii;
- every active reset-matrix lower and upper bound;
- additive position, rate, and generalized-force reset residuals;
- the existing derived reset radii.

Inactive rows, columns, and channel slots must be exactly zero. The canonical layer must
bind two distinct ABI v83 child digests—source and target—and verify mode identities,
event provenance, reset propagation, guards, and target continuity.

