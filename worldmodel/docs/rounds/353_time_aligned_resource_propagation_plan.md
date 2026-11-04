# Round 353 preregistration: time-aligned resource propagation

## Motivation

Round 352 commits an honest multi-epoch record: measured joint kinematics at
$t_1=t_0+\Delta t$ and measured contact/resource state at $t_0$. Those records may
not be consumed as one simultaneous physical state. Round 353 closes only this time-
alignment gap by performing a second, explicitly declared ABI-v19 propagation from
the resource epoch $t_0$ to the joint epoch $t_1$.

## Declared horizon model

The caller supplies a complete horizon ABI-v19 request and input transaction. It must
use:

- the Round-352 committed contact, mode, actuator-exposure, electrothermal, and source
  observations as prior state at $t_0$;
- the Round-352 committed measured joints as dynamics state at $t_1$;
- contact free velocity/gap observations declared for the interval ending at $t_1$;
- the same candidate, model, trajectory, and evidence identities;
- compliant, physical, and pipeline timestamps exactly equal to $t_1$;
- the unchanged contact, mobility, geometry, actuator, thermal, and source equations.

The propagation interval is therefore determined by the prior resource timestamps and
the horizon request timestamp. ABI v23 does not interpolate measurements or infer
missing contact inputs. It certifies one declared zero-order-hold/implicit ABI-v19
step; the caller remains responsible for the truth of horizon inputs and model
parameters.

## Atomic transaction

ABI v23 first byte-verifies the accepted ABI-v22 reconciliation certificate and
summary identities, then validates that every horizon prior pointer is identity- and
byte-equal to the committed Round-352 measured resource arrays. Horizon dynamics
states must be identity- and byte-equal to the committed measured joint array.

It invokes ABI v19 into private fixed-capacity scratch. Only when contact evolution,
stable support, prescribed-wrench balance, inverse dynamics, actuation,
electrothermal, and shared-source feasibility all pass does it copy the complete
horizon resource state to caller outputs. Any failure commits nothing.

For a requested subdivision count $N$, the verifier independently applies $N$
declared substeps of duration $\Delta t/N$ with correspondingly timestamped contact
inputs. Subdivision comparison is diagnostic: acceptance requires the preregistered
fixture difference to remain below tolerance, but does not establish convergence for
arbitrary stiff/hybrid systems.

Pre-seal execution has already established an important negative boundary: the
baseline dwell-qualified hybrid fixture passes as one `0.1 s` step, while a first
`0.05 s` substep loses stable-support qualification and correctly blocks at ABI-v19
stage 3. Subdivision is therefore not automatically invariant across a hybrid dwell
decision. Round 353 cannot seal until it either preregisters a genuinely
subdivision-compatible fixture with identical policy semantics or records the
  discontinuity as a failed required gate; changing policy thresholds merely to obtain
  a pass is not acceptable evidence.

The subsequent equation audit localized the failure to the verifier input, not lost
dwell history. For the sealed one-contact equilibrium, $W_{nn}=2$ and the required
normal impulse is $J_n=F\Delta t$, hence interval-consistent free velocity is
$v_{free,n}=-W_{nn}J_n=-2F\Delta t$. Reusing the full-step `-19.62 m/s` value at every
substep over-injected closing momentum and legitimately changed sustained contact to
impact. Scaling the declared horizon input by each substep duration preserves the
same policy and physical impulse law; 1/2/4/8 terminal resource differences are below
`3.1e-10`. The erroneous unscaled-input transition remains a useful negative fixture.

## ABI-v23 requirements

- fixed capacities inherited from ABI v19; no heap allocation;
- exact $t_0<t_1$, maximum-gap, and unit/frame/identity validation;
- byte-exact binding to accepted ABI-v22 joint and resource outputs;
- complete horizon contact inputs; no prediction substituted for absent evidence;
- unchanged ABI-v19 dynamics and force provenance;
- atomic all-family horizon resource commit or no writes;
- full output/input overlap rejection and malformed-contract no-write behavior;
- proposal-only, runtime-false, hardware-false, execution-false authority.

## Sealed gates

1. independent one-step contact/thermal/source temporal reference;
2. exact prior-state and measured-joint binding to accepted ABI v22;
3. horizon timestamps of every output equal $t_1$;
4. exact ABI-v18/v19/v15 force and physical-certificate provenance;
5. 1/2/4/8 subdivision diagnostic within preregistered fixture tolerance;
6. contact, joint, actuator, thermal, source, and input-record permutation invariance;
7. solver, unstable support, contact balance, actuator, thermal, and source failures
   atomically commit nothing;
8. stale/future/excessive gap, mismatched prior bytes, missing horizon contact input,
   identity/unit/frame/nonfinite/capacity/alias fail without write;
9. repeated aligned steps preserve monotone cumulative dissipation/exposure and
   bounded declared equilibrium diagnostics;
10. byte-deterministic replay, allocation-free warning-clean C17 ABI v23, ABI v1-v22
    package integrity, empirical timing disclosure, and nongranting authority.

## Claim boundary

Passing may establish time alignment for one declared ABI-v19 propagation and the
sealed fixture/subdivision regime. It cannot establish that horizon contact inputs are
sensor truth, general interpolation accuracy, arbitrary-step convergence, hybrid-event
localization, calibrated integration error, asynchronous multi-sensor fusion,
out-of-sequence correction, continuous-time truth, WCET, hardware safety, deployment,
or execution authority.
