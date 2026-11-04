# Round 452 preregistration: split-conformal measurement bound

## Objective

Derive a finite-sample symmetric measurement-error bound from a held-out calibration
set rather than accepting the bound without statistical construction. For absolute
calibration errors (s_1,\ldots,s_n\), miscoverage level \(\alpha\), and

\[
k=\lceil(n+1)(1-\alpha)\rceil,
\]

return the (k)-th order statistic when (1\le k\le n\); otherwise abstain because the
requested finite-sample level is unsupported by the available sample count.

## Preregistered gates

1. reproduce order-statistic selection, duplicate/tied scores, exact rank boundaries,
   and unsupported small-sample abstention;
2. require finite nonnegative calibration errors and an exact rational representation
   of \(\alpha\) to avoid rank ambiguity;
3. content-bind dataset, split, sensor, source type, embodiment, action-space, axis, and
   unit identities;
4. reject training/calibration overlap declarations, invalid rational levels, stale
   identities, unsorted hidden data, nonfinite scores, overflow, malformed shapes,
   reserved data, and aliases;
5. expose deterministic C17 ABI v116 and a bound receipt consumable by a later ABI v115
   calibration join;
6. grant no universal coverage claim, exchangeability proof, sensor calibration truth,
   controller/runtime authority, hardware approval, safety, or execution permission.

## Claim boundary

Passing will prove correct split-conformal rank arithmetic for a supplied calibration
sample under its declared split. Coverage still depends on exchangeability and data
quality, neither of which can be established from the numeric sample alone.
