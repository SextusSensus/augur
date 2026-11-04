# Round 350 preregistration: contact-aware joint tracking

## Motivation

Round 349 proves that a declared compliant-contact state can propagate atomically
through persistence, exact prescribed support loads, inverse dynamics, actuator,
electrothermal, and source feasibility. It does not close a feedback loop: joint
accelerations are supplied by the caller, no reference-tracking decrease is checked,
and physical feasibility is not coupled to a controller-state transition.

Round 300 separately accepted a finite-scenario Python CLF-CBF velocity controller.
That result supplies a reasoning precedent, not native evidence: it does not use the
ABI-v19 contact-load transaction, articulated inverse dynamics, actuator envelopes,
thermal state, or shared-source state. Round 350 must bridge these strands without
claiming that either already proves actuator tracking or general closed-loop stability.

## Mathematical contract

For every active revolute or prismatic joint $j$, with measured state
$(q_j,v_j)$, reference $(q_j^*,v_j^*,a_j^*)$, and positive gains, propose

$$
a_j = a_j^* + k_{p,j}(q_j^*-q_j)+k_{d,j}(v_j^*-v_j).
$$

Under a declared zero-order-hold acceleration over `dt`, predict

$$
q_j^+ = q_j + dt\,v_j + \tfrac12dt^2a_j,\qquad
v_j^+ = v_j + dt\,a_j.
$$

The dimensioned quadratic tracking witness is

$$
V = \tfrac12\sum_j\left(k_{p,j}(q_j-q_j^*)^2+(v_j-v_j^*)^2\right).
$$

The proposed step is tracking-certified only when all quantities are finite, units
and joint identities match, gains and `dt` are positive, acceleration and velocity
bounds hold, and

$$
V^+ \le \rho V + \epsilon,
$$

for caller-declared $0\le\rho\le1$ and nonnegative numerical tolerance
$\epsilon$. At an equilibrium where $V\le\epsilon$, nonincrease replaces strict
contraction. This is a one-step declared-model Lyapunov witness, not a theorem of
global or robust stability.

## ABI-v20 composition

Add a fixed-capacity C ABI that accepts:

- one ABI-v19 request and input bundle;
- one reference/gain/bound record for every non-fixed dynamics joint;
- the current ABI-v9 joint dynamics states;
- a declared step duration and Lyapunov contraction bound.

The implementation copies the current dynamics states into bounded local storage,
replaces active-joint acceleration with the computed-acceleration proposal, redirects
the nested ABI-v15 physical inputs to that local candidate, and invokes ABI v19. It
must not modify caller inputs or bypass prescribed contact-force provenance.

The output contains per-joint errors, proposed acceleration, predicted state, effort
and actuator witness, $V,V^+$, contraction residual, the complete ABI-v19
certificate, and separate tracking/physical blocking stages. Candidate predicted
joint state plus all ABI-v19 persistent state families commit atomically only when
tracking contraction and ABI-v19 feasibility both pass.

Malformed identity, count, unit, frame, time, nonfinite, bound, capacity, or alias
contracts return before any output write. A well-formed tracking-bound failure or
ABI-v19 physical abstention publishes a noncommitting certificate. Runtime,
hardware, and execution flags remain false.

## Sealed gates

1. independent scalar and multi-joint computed-acceleration references;
2. exact one-step kinematics and Lyapunov witness;
3. finite-horizon monotone tracking decrease in a contact-supported analytic plant;
4. the exact ABI-v18 force is preserved through ABI-v14/v9/v15/v19/v20;
5. actuator effort, electrical, thermal, and source feasibility gate every commit;
6. saturation, contraction, solver, contact, actuator, and thermal failures commit no
   joint or persistent physical state;
7. joint/body/contact permutation and rigid-frame covariance where applicable;
8. invalid identity/unit/time/count/nonfinite/capacity/alias inputs fail without write;
9. fixed-capacity allocation-free native implementation, warning-clean C17 consumer,
   deterministic replay, timing distribution, and ABI-v1-v19 package integrity; and
10. proposal-only, runtime-inactive, hardware-false, execution-false authority.

## Claim boundary

Passing may establish bounded one-step and finite-horizon reference contraction for
the declared discrete articulated/contact model while every proposed step remains
physically feasible. It cannot establish state-estimation truth, unmodeled-dynamics
robustness, delay robustness, actuator servo realization, continuous-time stability,
recursive feasibility for arbitrary references, WCET, hardware safety, deployment,
or execution authority.
