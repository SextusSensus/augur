# Round 379 semantic uncertainty interface design

## State model

The generic bounded state is an affine set

$$
\mathcal X=\left\{\bar x+\sum_{i=1}^{m}g_i\xi_i:\xi_i\in[-1,1]\right\},
$$

with dimension $d$, stable semantic IDs for the $m$ axes, coordinate units, frame,
timestamp interval, sensor/contact identity, and provenance. The ABI uses fixed compile-
time storage bounds, but `dimension`, `axis_count`, and negotiated consumer capacity are
runtime fields. Therefore the fixture's nine axes are data, not a universal constant.

## Capacity negotiation

The consumer declares an accepted axis capacity $c$ and one of two policies:

1. `EXACT_OR_ABSTAIN`: accept only if $m\le c$;
2. `OUTWARD_BOX`: if $m>c$, preserve $c-d$ semantic axes and replace every discarded
   axis with at most one nonnegative pure axis per coordinate.

The second policy requires $c\ge d$. Preserved axes are chosen by descending normalized
squared magnitude, with semantic ID as a deterministic tie-breaker. For discarded set
$D$, coordinate $j$ receives radius

$$
r_j=\sum_{i\in D}|g_{ji}|.
$$

This is a conservative enclosure because

$$
\left|\sum_{i\in D}g_{ji}\xi_i\right|\le
\sum_{i\in D}|g_{ji}|=r_j.
$$

It generally destroys cross-coordinate and temporal correlation, so it must emit a
coarsening receipt containing all discarded IDs, the new pure-axis IDs and radii, and an
explicit semantic-loss flag.

## Authority rule

An exact result and a coarsened result are different authority classes. Neither grants
robot execution, but downstream software must be able to require exactness. A request for
exactness cannot be satisfied by a geometrically conservative coarsening.

## ABI v43 mapping

ABI v43 maps into a two-coordinate state $(q,j)$ with velocity and acceleration units.
Its nine-axis witness maps exactly when $c\ge9$. With outward-box policy and $c=4$, two
semantic axes can be preserved and the rest become pure Q/J radii, reproducing the
mathematical structure of the legacy reduction while making the semantic loss explicit.

