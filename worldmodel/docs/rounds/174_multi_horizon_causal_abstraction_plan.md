# Round 174 — Multi-Horizon Causal Abstraction Plan

## Scientific question

Can a structured reasoning system compress numerically distinct futures without
discarding physically persistent, goal-relevant, rare high-impact, or
irreversible consequences?

## Mathematical commitment

For branch trajectory \(\tau\), construct a deterministic abstraction map

\[
\Phi_{g,H,\epsilon}(\tau)=
(q_H(\tau),q_g(\tau),q_P(\tau),q_R(\tau),q_I(\tau)),
\]

where the components quantize horizon-indexed physical state, goal cost, causal
persistence, risk, and irreversibility. Define

\[
\tau_i\sim\tau_j \Longleftrightarrow
\Phi_{g,H,\epsilon}(\tau_i)=\Phi_{g,H,\epsilon}(\tau_j).
\]

Because equivalence is equality under one fixed map, reflexivity, symmetry, and
transitivity are testable by construction. We will not call arbitrary pairwise
distance-threshold clustering an equivalence relation because it need not be
transitive.

## Physics commitment

Each rollout must satisfy, within preregistered tolerances,

\[
m(v_{k+1}-v_k)=J_k,
\qquad
x_{k+1}-x_k=\tfrac{1}{2}(v_k+v_{k+1})\Delta t,
\]

with SI units: kg, m, m/s, s, and N·s. Non-finite values, negative mass,
probability errors, identity errors, dimensional-contract changes, and excessive
residuals must be refused.

## Falsification fixtures

- two microscopically different branches that physically reconverge and merge;
- one persistent intervention that must remain distinct;
- one kinematically ordinary but rare high-impact irreversible branch that must
  remain distinct;
- momentum and position-law violations that must be rejected;
- threshold, horizon, goal, and risk ablations that must change abstraction in
  predicted directions.

The fixture is analytical. Passing proves implementation and mathematical
properties only, not that the abstraction thresholds are empirically correct.
