# Round 363 preregistration: joint residual-derivative transition sets

## Motivation

ABI v32 propagates separate interval boxes for $Q$ and $J$. Because both depend on the
same curvature and predecessor state, componentwise boxes lose their correlation and
can admit impossible combinations. Round 363 will represent the local $(Q,J)$ state
as a bounded two-dimensional affine set.

## Proposed representation

Use a center $c\in\mathbb R^2$ and fixed-capacity generator matrix
$G\in\mathbb R^{2\times p}$ with coefficients $\xi\in[-1,1]^p$:

$$x=(Q,J)^T=c+G\xi.$$

For fixed cell width $w$ and curvature interval represented by a new generator, the
linear transition is

$$
x^+=\begin{bmatrix}1&w\\0&1\end{bmatrix}x+
\begin{bmatrix}\tfrac12w^2\\w\end{bmatrix}K.
$$

Containment will use a deliberately bounded, preregistered sufficient test; failure of
that sufficient test must abstain and must not be called proof of disjointness.

The sufficient certificate uses generator provenance matching. Every predecessor
generator identifier must occur in the successor with vector exactly $Ag_i$, where
$A=\left[\begin{smallmatrix}1&w\\0&1\end{smallmatrix}\right]$. The curvature interval
is represented by a dedicated zero-centered generator and must occur with vector
$[\frac12w^2,w]^Tg_K$. The successor center must equal the propagated center.
Additional successor generators are permitted as symmetric slack. This is a direct
constructive containment proof. A rotated, split, merged, or otherwise equivalent
generator basis can fail this test even when true containment holds; that outcome is
"not certified," not "disjoint."

## Preregistered gates

1. zero-generator exact reduction to ABI v32 singleton transitions;
2. analytic affine-set propagation under signed curvature;
3. sampled shared-coefficient trajectory enclosure;
4. demonstrated exclusion of an impossible box-corner combination;
5. insufficient-containment and truly inconsistent negative controls kept distinct;
6. hybrid ambiguity atomic abstention;
7. generator identity/order/frame/unit/provenance/validity binding;
8. rank/capacity/nonfinite/alias atomic failure;
9. identity permutation and common-basis covariance;
10. downstream rollback, replay, allocation, package, C17, timing, and authority.

## Claim boundary

Passing will establish bounded affine-set propagation and a sufficient containment
certificate. It will not prove exact general zonotope containment, global trajectory
existence, derivative truth, convergence, event timing, WCET, hardware safety,
deployment, or authority.
