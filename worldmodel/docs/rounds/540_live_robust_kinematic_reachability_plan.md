# Round 540 live robust kinematic reachability: sealed evidence

Status: sealed; preregistered before implementation  
Target ABI: v203

## Objective

Evaluate position and velocity body-action channels from ABI v202 under an explicit
future motion horizon and declared body-coordinate velocity/acceleration limits.
Prove a pointwise-robust constant-acceleration reachability statement over the current
state interval without treating the age interval from ABI v201 as a future horizon.

## Timing correction established by audit

ABI v201 `elapsed_seconds` measures time since a prior command reference. It is not
the duration allowed to reach the new proposal. ABI v203 therefore requires a new,
content-addressed motion policy containing a strictly positive future horizon for
each modeled target channel. No duration is inferred from sampling age, controller
frequency, or adapter latency.

## Position-channel theorem

For target position $q$, current body-position interval $P=[p_l,p_u]$, current
body-velocity interval $V=[v_l,v_u]$, and horizon $T>0$, consider the constant
acceleration selected for a realized state $(p,v)$:

$$a(p,v)=\frac{2(q-p-vT)}{T^2}.$$

The exact interval hull over $P\times V$ is

$$A=\left[\frac{2(q-p_u-v_uT)}{T^2},
          \frac{2(q-p_l-v_lT)}{T^2}\right].$$

The terminal velocity is $v_f=2(q-p)/T-v$, with exact interval hull

$$V_f=\left[\frac{2(q-p_u)}{T}-v_u,
            \frac{2(q-p_l)}{T}-v_l\right].$$

Because velocity is affine in time under constant acceleration, its maximum absolute
value occurs at an endpoint. With declared limits $a_{\max}\ge0$ and $v_{\max}\ge0$,
the channel is pointwise robustly reachable exactly under this profile when

$$\max(|A_l|,|A_u|)\le a_{\max}$$

and

$$\max(|v_l|,|v_u|,|(V_f)_l|,|(V_f)_u|)\le v_{\max}.$$

The quantifier is $\forall(p,v)\in P\times V\;\exists a(p,v)$, not one common
open-loop acceleration for every uncertain state.

## Velocity-channel theorem

For target velocity $q$ and current velocity interval $V$, use
$a(v)=(q-v)/T$. Its exact interval is
$[(q-v_u)/T,(q-v_l)/T]$. Acceleration and endpoint-speed limits are evaluated with
the same inclusive boundary convention.

## Required gates

1. Export a fixed-capacity C17 ABI v203.
2. Require bound ABI v202, feasible ABI v201, exact ABI v199 materialization, and the
   exact current ABI v196 ingress retained by ABI v202.
3. Bind a content-addressed policy with one unique entry for every direct position or
   velocity relation and no entry for unsupported action modes.
4. For position actions, require the matching current typed velocity state and apply
   the exact ABI v202 sign/scale to its interval.
5. Evaluate the preregistered interval equations without nominal-value substitution,
   unit inference, epsilon relaxation, or hidden saturation.
6. Accept exact equality at declared speed and acceleration limits.
7. Distinguish missing velocity evidence, policy mismatch, speed, acceleration, and
   joint speed-and-acceleration abstentions.
8. Test robot and virtual mappings, revolute and linear coordinates, negative sign,
   interval uncertainty, zero displacement, boundary equality, and policy order.
9. Reject lineage substitution, duplicate/missing policy channels, unsupported policy
   entries, reversed/invalid intervals, zero/nonfinite horizon, nonfinite overflow,
   trailing data, capacity, malformed input, and aliasing.
10. Keep overall-action feasibility, dynamics-model validity, causality, collision,
    controller, policy, hardware, safety, deployment, runtime, and execution authority
    false.
11. Pass complete Windows/Linux and independent installed-SDK gates.

## Claim boundary

Passing will prove only pointwise-robust reachability under the explicitly declared
constant-acceleration profile for position and velocity channels. It will not prove a
single open-loop input works for all states, actuator torque suffices, multibody
coupling or contacts are respected, effort/gripper actions are feasible, trajectories
are collision-free, feedback is stable, or execution is safe or authorized.

## Sealed verification

- Robot and virtual mappings pass with interval uncertainty and a negative-sign body
  transform; position and velocity equations match preregistered values.
- Exact limit equality and zero-displacement/zero-limit cases pass; policy permutation
  does not affect correspondence.
- Missing velocity and policy, speed, acceleration, and combined violations have
  distinct abstentions; malformed and substituted inputs reject atomically.
- Complete suites pass 223/223 on Windows and 224/224 on Ubuntu 24.04 Linux.
- Installed consumers report ABI v203 and all 202 installed public headers are
  byte-identical to source on both platforms.
- Overall-action feasibility and every downstream authority field remain false.
