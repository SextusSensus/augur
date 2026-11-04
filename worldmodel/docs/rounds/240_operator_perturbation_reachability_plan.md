# Round 240 Plan: Operator-Perturbation Reachability

Let the effective contact operator vary in a symmetric interval
`A=A0+DeltaA`, alongside interval demand and friction. First certify positive
definiteness for the entire operator box using Weyl's inequality:

`lambda_min(A) >= lambda_min(A0)-||DeltaA||2`,

with the safe elementwise-radius bound
`||DeltaA||2 <= sqrt(||R_A||1 ||R_A||infinity)`.

For the center contact mode, construct an elementwise radius `R_M` for its mode
matrix: active normal/stick rows inherit the corresponding `A` row radii, and slip
constraint rows inherit friction radii. With `B=M0^-1`, bound
`|B DeltaM| <= |B| R_M`; require its infinity norm below one. Combine demand and
matrix forcing under the Neumann inverse bound to enclose impulses. Enclose
`w=A lambda-d` with center-operator, operator-on-center-state, and bilinear
operator/state perturbation terms. Finally certify every mode inequality.

Require nonvacuous one-to-three-contact boxes with slip; exhaustive symmetric
operator/demand/friction corners for one-contact cases; more than 20,000 sampled
multi-contact interiors; SPD preservation; point agreement; inclusion of Round
239 zero-operator-radius hulls; monotone widening; reflection and permutation;
SPD, contraction, and mode-boundary abstention; replay; invalid refusal; and
nongranting output.

This is a conservative elementwise operator-box certificate inside one mode. It
does not infer physically correlated operators from robot parameters, cross mode
boundaries, cover persistent feedback, prove real-time operation, or authorize
hardware execution.
