# Round 85 Plan: Closed Post-Probe Rollout

Date preregistered: 2026-08-09  
Status at preregistration: no Round 85 rollout executed

## Question

Does accepted Round 84 one-step authority survive one recursive state update
when the second transition receives predicted rather than recorded object state?

## Construction

For every Round 81 context, use exactly one observed Round 82 probe outcome to
initialize object and robot state and the frozen episode fingerprint. Enumerate
all seven first actions and all forty-nine two-action continuations.

At the first post-probe step, candidate and observable baseline receive the
same observed state. At the second step they receive their own predicted object
position and velocity. Robot position advances by the declared commanded
kinematics `r[t+1] = r[t] + dt * action[t]`; this rule must agree with the
recorded simulator robot state within `0.001 m`. The episode latent remains
fixed. No recorded child object state, contact, impulse, sibling result,
friction, context ID, or role may enter recursive inference.

Round 85 fits and selects nothing. It evaluates the frozen Round 84 candidate,
its serialized observable fallback, and state persistence. Source and external
roles are reported separately.

## Gates

Acceptance requires exact immutable lineage; exact 48-context 2,688-branch
closed construction; causal isolation; finite bounded runtime output; exact
first-step agreement with direct Round 84 inference; commanded robot-kinematic
agreement; at least 5% candidate improvement over the observable baseline and
10% over persistence at depth 2 in both roles; no candidate depth/role worse
than the baseline by over 3%; aggregate error growth from depth 1 to depth 2 no
greater than 2x; depth-2 contact balanced accuracy at least 0.65 source and
0.70 untouched; and strict refusals, deterministic repetition, independent
child-process reproduction, and unchanged upstream bytes.

Metrics use the same normalized displacement, velocity, impulse, contact-error
aggregate as Rounds 83-84. Thresholds cannot change after execution.

## Claim boundary

Passing establishes a two-step simulated closed post-probe rollout. It does not
establish longer-horizon stability, planning, policy, real-probe safety,
hardware, or deployment authority.
