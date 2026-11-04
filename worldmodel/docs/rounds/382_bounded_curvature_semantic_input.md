# Round 382: bounded curvature semantic input

## Result

**PASS.** ABI v46 adds an independently bounded current-step curvature variable to the
negotiated Q/J affine state and maps it through the Taylor transition as a new semantic
axis.

## Verified result

For duration $h=10^{-3}$ and certified curvature radius $r_k$, the appended axis is

$$
g_k^{qj}=\left(\tfrac12h^2r_k,hr_k\right).
$$

The focused verifier establishes:

- capacity 10: 9/9 exact bounded-curvature transitions;
- capacity 9: 8 exact transitions and one explicit no-transition witness;
- exact center and curvature-axis Taylor arithmetic;
- curvature identity, partition, sensor, contact, frame, units, and provenance binding;
- exact affine geometry under order-independent accurate summation;
- zero radius, ID collision, identity mismatch, nonfinite duration, evidence, certificate,
  and alias failures are atomic;
- native/C17 suite: 49/49;
- execution authority remains false.

## Identity finding

The final ABI v43 state already contains ID `8007`, representing curvature propagated
from the preceding cell. Reusing `8007` for an independent current-step curvature variable
would falsely assert shared identity. The fixture therefore uses collision-checked,
state-qualified current-step curvature IDs while retaining each certified center and
radius.

## Capacity finding

Nine axes were necessary for exact Q/J semantics in Round 377. An independent current-step
curvature variable is a tenth semantic degree of freedom. Therefore capacity ten, not
nine, is required for the full exact transition on the frozen witness.

## Numerical note

Naive sequential radius sums differed by up to $6.46\times10^{-27}$ depending on addition
order, even though every stored axis matched exactly. The verifier uses accurate,
order-independent summation for the set audit. ABI v46 does not enlarge an exact semantic
axis merely to accommodate one interval-materialization summation order.

Implementation: `native/worldmodel_bounded_curvature_transition.cpp`. Verifier:
`experiments/382_bounded_curvature_transition_harness.py`. Receipt:
`data/round-382-bounded-curvature-transition.json`.

## Claim boundary

This establishes constant-over-step bounded curvature. It does not establish temporal
persistence, snap bounds, nonlinear/contact dynamics, WCET, safety, or deployment.

