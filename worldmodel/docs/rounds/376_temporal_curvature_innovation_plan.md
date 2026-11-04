# Round 376 preregistration: temporal curvature innovation

## Question

Can the local Taylor-curvature uncertainty used by adjacent cells be represented as a
persistent physical lineage with bounded innovation, while preserving every certified
cell interval and transition?

## Physical hypothesis

Let the uncertain curvature over cell $t$ be

$$
k_t = k_0 + \sum_{u=1}^{t}\eta_u,
\qquad |\eta_u|\le\rho_u.
$$

Here $k_0$ is a persistent correlated curvature variable and $\eta_u$ is a bounded
innovation. If the independently certified intervals $K_t=[k_t^-,k_t^+]$ admit such a
construction with innovations materially smaller than their full radii, then temporal
identity can be retained without treating every cell curvature bound as unrelated.

This is a set-membership model, not a statistical independence assumption. The innovation
bounds must be derived from interval geometry or an explicit higher-derivative physical
bound; they may not be chosen to make the metric pass.

## Method

1. Extract every frozen curvature interval and lineage from ABI v42.
2. Compute the minimum outward-rounded innovation radii required for a shared persistent
   curvature representation.
3. Construct propagated Q/J affine axes from persistent curvature and innovations.
4. Verify cell containment and all seven transitions before measuring representation
   loss.
5. Compare against two preregistered alternatives: legacy independent curvature and a
   diagnostic zero-innovation model.
6. Reject the persistent model if it requires an unsupported cross-cell regularity bound.

## Gates

1. every original curvature interval is enclosed;
2. all Q/J cell intervals remain enclosed;
3. all seven frozen transitions remain certified;
4. generator IDs retain exact dynamical meaning across cells;
5. required capacity never exceeds eight upstream or four at the legacy boundary;
6. innovation bounds are minimal and outward-rounded under the declared interval model;
7. results are invariant to storage and generator order;
8. no threshold, scale, evidence, or authority flag changes;
9. diagnostic zero-innovation results are never reported as certified;
10. any improvement is reported separately from physical support for the model.

## Decision rule

Pass only if a physically justified temporal curvature contract preserves all existing
certificates and strictly reduces curvature-attributed representation loss. If interval
evidence alone cannot justify the required correlation, record that the legacy four-axis
boundary needs greater capacity instead of asserting false persistence.

