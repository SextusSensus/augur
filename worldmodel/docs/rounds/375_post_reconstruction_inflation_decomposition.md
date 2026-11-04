# Round 375: post-reconstruction inflation decomposition

## Result

**PASS.** Every ABI v36 prefix metric was reproduced as an additive ledger of
initial-state, curvature, and fresh cell-enclosure contributions. The decomposition is
unchanged when lineage storage and generator enumeration are reversed.

## What ABI v36 measures

For each prefix, ABI v36 accumulates the radii discarded by ABI v34. If
$(e_q,e_j)$ is the accumulated representation error and the preceding cell has width
$h$, then

$$
e_q^+ = e_q + h e_j + d_q,
\qquad
e_j^+ = e_j + d_j,
$$

where $(d_q,d_j)$ is the current cell's discarded radius. The normalized metric is

$$
I = \frac{e_q}{s_q}+\frac{e_j}{s_j}.
$$

In the frozen fixture, $s_q=s_j=1$. The threshold is exactly zero, so any nonzero
representation loss makes a prefix unusable; this is deliberately stricter than merely
certifying transition containment.

## Attribution

All nine prefix metrics reconcile to within $10^{-23}$. Four prefixes have zero loss.
The five nonzero-loss prefixes divide as follows:

- two first nonzero cases are entirely fresh cell-enclosure slack, with metrics
  $8.068008451063558\times10^{-17}$ and
  $5.032734545380156\times10^{-17}$;
- three later cases are dominated by discarded curvature axes, with metrics near
  $2.5003127\times10^{-9}$, $2.5003126\times10^{-9}$, and
  $7.5021877\times10^{-9}$;
- initial-state uncertainty contributes zero representation loss in this fixture.

At the worst prefix, the curvature-attributed component is
$7.502187499965864\times10^{-9}$ and fresh slack contributes only
$1.512275309330864\times10^{-16}$. Thus more than 99.999997 percent of that loss is
curvature-attributed.

## Interpretation

ABI v42 solves the eight-slot full-lineage construction problem. The remaining loss is
introduced downstream when ABI v34 maps as many as eight correlated axes to the legacy
four-axis ABI v33 representation: two non-remainder axes are preserved and all remaining
axes become pure Q/J remainder budgets. Repeatedly introduced local curvature axes are
therefore enclosed safely but lose their temporal identity.

Changing the selection tie-breaker cannot establish zero loss because the four-axis
target cannot retain all independent source axes. Likewise, zeroing curvature loss is an
invalid diagnostic counterfactual: it would understate certified uncertainty.

The defensible next intervention is a stronger physical model of curvature through time:
a persistent correlated curvature state plus an explicitly bounded innovation. If that
hypothesis is supported, successive local curvature axes may be represented as one
persistent lineage and small innovations rather than unrelated full-radius axes. If it
is not supported, the loss is physically necessary and the zero threshold cannot be met
without increasing downstream representational capacity.

## Evidence and claim boundary

The machine-readable ledger is
`data/round-375-post-reconstruction-inflation-decomposition.json`; the independent probe
is `experiments/375_post_reconstruction_inflation_decomposition.py`.

This round diagnoses one frozen construction. It does not prove temporal curvature
correlation, justify a smaller uncertainty bound, modify the threshold, grant authority,
or establish deployment readiness.

