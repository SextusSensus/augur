# Round 373: minimum transition-feasible generator capacity

## Result

**CORRECTED RESULT — raw capacity was not the primary variable.**

The initial sweep over the ABI v38 source sets found no feasible selection through six
correlated slots. Direct audit showed why: those sets were independently initialized at
each cell rather than forming one exact affine lineage. No subset capacity can restore
coefficients that were never propagated.

## Full-lineage reconstruction

Starting from each order-zero affine set, the corrected probe:

1. propagates every nonzero generator by $(g_Q,g_J)\mapsto(g_Q+w g_J,g_J)$;
2. appends the predecessor curvature generator
   $(\tfrac12w^2r_k,wr_k)$;
3. assigns fresh destination remainder IDs so propagated correlated axes are never reused
   as pure-axis roles;
4. adds only the outward slack required to contain the independently propagated cell
   intervals; and
5. when eight slots are full, merges new slack into an existing compatible nonnegative
   pure axis and designates that axis as the destination remainder.

Without the final merge, the order-four cell needs a ninth generator solely for a
$5.5021955699340474\times10^{-20}$ Q slack while a compatible
$5.75164884731432\times10^{-20}$ pure-Q axis already exists. Merging them is conservative
and avoids a public capacity increase.

## Evidence

The reconstructed nine-cell mesh stays within eight generators and replays ABI v34,
ABI v35, and ABI v36 successfully. All **7/7** reduced transitions are certified. The
ABI v36 maximum decreases from the earlier refined value
$2.0020937586836282\times10^{-8}$ to
$7.502187651193396\times10^{-9}$. Under the deliberately zero threshold, 4 of 9 prefixes
are usable, so the mesh remains nongranting.

## Scientific conclusion

The minimum raw capacity is at most eight when generator roles and lineage are constructed
correctly. A ninth independent axis is unnecessary for this fixture. The decisive change
is structured lineage propagation plus conservative compatible-axis merging, not a wider
array or a different selection heuristic.

## Claim boundary

This is a verified Python reconstruction probe, not yet a promoted native ABI. It proves
the construction is feasible for the frozen fixture, not for arbitrary horizons,
dimensions, contacts, or robot dynamics. It makes no convergence, WCET, hardware-safety,
deployment, or execution claim.

