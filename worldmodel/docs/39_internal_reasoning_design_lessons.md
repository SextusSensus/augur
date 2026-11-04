# Internal Reasoning Design Lessons

## Status and use

This document records design lessons for investigation. It is not a bibliography,
does not identify its informal learning inputs, and must not be used as evidence
for scientific or deployment claims. Every idea below requires formalization,
comparison with primary research, implementation, and controlled evaluation.

## 1. An event should be modeled by its evolving consequences

An instantaneous transition is an incomplete representation of an event. For a
belief state (b_t), action (a_t), and horizon (h), the useful object is a
horizon-indexed consequence distribution:

\[
p(b_{t+1:t+h}, c_{t+1:t+h}, r_{t+1:t+h}\mid b_t,a_t,g),
\]

where (c) denotes contacts or constraints, (r) denotes task consequences,
and (g) denotes the active goal. The same initial change can be harmless at a
short horizon and important at a longer horizon. Evaluation therefore cannot be
reduced to one-step state error.

Design implication: report error, calibration, constraint violations, and task
regret separately at short, medium, and long horizons.

## 2. Temporal scale should control representational detail

Near-term prediction needs dimensioned physical detail such as pose, velocity,
force, contact, and uncertainty. Longer-horizon reasoning often needs stable
task abstractions such as subgoal completion, resource state, safety state, and
dependency state. Let

\[
z_t^{(k)}=\phi_k(b_t), \qquad \Delta t_1 < \Delta t_2 < \cdots < \Delta t_K,
\]

where each abstraction (phi_k) operates at a different temporal resolution.
Cross-scale consistency requires a coarse prediction to agree with the
aggregation of compatible fine predictions:

\[
D\!\left(\hat z_{t+m}^{(k+1)},
\phi_{k+1}(\hat b_{t+1:t+m})\right) \leq \epsilon_k.
\]

Design implication: do not recursively predict every low-level variable across
the full task horizon. Build explicit short-horizon physical and longer-horizon
task heads, then test their consistency.

## 3. Future branches are task-relative equivalence classes

Raw trajectory inequality does not imply a decision-relevant branch. For
candidate futures (	au_i,	au_j), define a task- and resolution-conditioned
equivalence relation:

\[
\tau_i \sim_{g,\epsilon,h} \tau_j
\iff
d_g(\tau_i,	au_j;h)\leq\epsilon
\land
\left|R_g(\tau_i)-R_g(\tau_j)\right|\leq\epsilon_R.
\]

Reasoning may operate over the quotient space
(mathcal T/\!\sim_{g,\epsilon,h}) rather than enumerating every numerically
distinct trajectory. This makes branching conditional on the question, sensing
resolution, horizon, and decision threshold.

Design implication: introduce branch merging in planning. Two rollouts may
reconverge to one operational state even when their histories differ.

## 4. Preserve differences that causally persist

A perturbation deserves a distinct branch when its downstream effect survives,
amplifies, changes constraints, or changes the optimal action. A preliminary
causal-persistence score for intervention (delta) is

\[
P_h(\delta)=\sum_{k=1}^{h}\gamma^{k-1}
d_g\!\left(F^k(b_t,a;\delta),F^k(b_t,a;0)\right).
\]

Low (P_h) supports merging only when uncertainty about the estimate is also
small. High persistence, threshold crossings, or policy changes require the
branch to remain explicit.

Design implication: train and evaluate on paired interventions that include
both transient differences and persistent downstream changes.

## 5. Probability is not the same as relevance

Low-probability futures cannot be removed solely because they are unlikely.
Branch relevance must include consequence and propagation:

\[
Q(\tau)=f\!\left(p(\tau), I_g(\tau), P_h(\tau), U(\tau),
\text{reversibility}(\tau)\right).
\]

A rare catastrophic or irreversible outcome may require preservation even when
its probability is small. Conversely, many probable microscopic variations may
be merged if they produce the same task outcome.

Design implication: separate probability thresholds, risk thresholds, and
branch-merging thresholds. Safety-critical branches must have an independent
retention rule.

## 6. Prediction must remain a closed feedback process

Long forecasts should not become fixed stories. The operational loop is:

\[
b_t \rightarrow \text{candidate actions} \rightarrow
\text{multi-horizon futures} \rightarrow \text{risk-aware proposal}
\rightarrow o_{t+1} \rightarrow b_{t+1}.
\]

The discrepancy between predicted and observed consequence must update belief,
uncertainty, support, and the next plan. A model that cannot detect divergence is
not reliable merely because its initial rollout was plausible.

Design implication: add online innovation tests and replan triggers to the
runtime contract before any closed-loop deployment work.

## 7. Continuity has several distinct forms

The system should test separately for:

- physical state continuity;
- object identity and existence continuity;
- causal attribution continuity;
- other-agent response continuity;
- goal and constraint continuity.

Collapsing these into one prediction metric can hide severe failures. For
example, low pose error does not prove correct causal attribution, and correct
object persistence does not prove continued goal feasibility.

## Proposed research gates

1. Compare a single-scale rollout against a multi-timescale model at equal
   parameter and compute budgets.
2. Measure whether task-conditioned branch merging reduces planning cost without
   increasing regret or safety violations.
3. Test causal-persistence estimates on transient, amplifying, reconvergent, and
   threshold-crossing interventions.
4. Verify that rare high-impact futures survive pruning.
5. Measure prediction–observation innovation and the latency of replanning after
   model divergence.
6. Require ablations for horizon, resolution, goal conditioning, persistence,
   uncertainty, and reversibility.

These are candidate requirements for future rounds, not accomplished results.
