# Round 544 live affine acceleration witness: sealed plan

Status: sealed  
ABI: v207

## Objective

Turn ABI v203's pointwise robust existence result into an explicit, deterministic
initial-state-conditioned constant-acceleration witness for every direct position or
velocity action channel. This supplies the acceleration semantics required before a
live inverse-dynamics join.

## Gap established by audit

ABI v203 proves $\forall x\in X\;\exists a(x)$, but does not publish the witness map.
A single fixed open-loop acceleration generally cannot reach one target from every
uncertain initial state. Feeding only the interval hull into inverse dynamics would
therefore confuse a set of state-dependent witnesses with one coherent action. The
witness must be made explicit as a function of the measured initial state.

## Mathematical contract

For a position target $q$, horizon $T>0$, initial position $p$, and initial velocity
$v$, publish

$$
a(p,v)=k_p p+k_vv+b,
\quad k_p=-\frac{2}{T^2},\quad k_v=-\frac{2}{T},\quad b=\frac{2q}{T^2}.
$$

Substitution gives $q=p+vT+\tfrac12aT^2$ exactly. For a velocity target,

$$
a(v)=k_vv+b,
\quad k_v=-\frac1T,\quad b=\frac qT,
$$

which gives $q=v+aT$ exactly. These affine functions are Skolem witnesses for the
ABI v203 quantifier. Their interval images must reproduce the sealed ABI v203 required-
acceleration bounds exactly within a preregistered floating-point tolerance.

The comparison tolerance is
$64\epsilon\max(1,|x|,|y|)$ for compared binary64 values $x,y$, where
$\epsilon$ is `DBL_EPSILON`. This tolerance covers expression reassociation only; it
does not relax any physical interval or acceleration limit.

The law is evaluated once from a current initial-state measurement and then denotes a
constant acceleration over the declared horizon. It is not a continuously applied
feedback controller.

## Required gates

1. Export a fixed-capacity C17 ABI v207.
2. Consume exact ABI v203 reachability, ABI v202 semantic binding, ABI v199
   materialization, and ABI v196 current-ingress identities.
3. Require ABI v203 to be reachable with exact interval math and no overall-action,
   dynamics, collision, controller, hardware, safety, or execution authority.
4. Publish $k_p,k_v,b,T$ for every direct position/velocity target channel.
5. Reconstruct the exact position and velocity body-coordinate intervals from the
   sealed semantic relation and current snapshot.
6. Prove algebraically in tests that endpoint substitution reaches the requested
   position or velocity target.
7. Require the affine interval image to equal ABI v203's acceleration interval and
   remain within its declared acceleration limit.
8. Exercise angular/linear position and velocity, negative adapter sign, nonunit
   scale, robot and virtual targets, interval endpoints, zero-width state, horizon
   variation, action permutation, state permutation, lineage substitution, malformed
   intervals, trailing data, aliasing, and byte determinism.
9. Cross-check generated laws against direct equations on deterministic random states
   drawn inside the certified intervals.
10. Keep continuous-feedback, inverse-dynamics, actuator, calibration, collision,
    controller, hardware, safety, deployment, runtime, and execution authority false.
11. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove an explicit constant-acceleration witness selected as an affine
function of the initial state for every ABI v203 kinematic channel. It will not prove
that a controller can observe the state without error, update continuously, track the
profile, satisfy coupled multibody dynamics, avoid collision, or execute safely.
