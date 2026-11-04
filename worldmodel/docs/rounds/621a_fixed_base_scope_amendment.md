# Round 621 amendment: fixed-base articulated scope

Status: active amendment recorded before Round 621 sealing  
Date: 2026-08-17

## Reason

Implementation and evidence audit showed that a floating-base articulated transition
cannot be certified by composing the existing prescribed-support feasibility ABI with
fixed-base inverse dynamics. A real floating mechanism requires one coupled
generalized system with six base degrees of freedom plus all joint coordinates,
including base-link inertia cross terms and contact Jacobians acting on both base and
joints.

Treating a caller-supplied base acceleration or articulated reaction wrench as though
the model had predicted it would violate the project's causal-reconstruction rule.

## Amended Round 621 boundary

Round 621 must seal the fixed-base portion of ABI v268 only:

- exact zero-joint reduction to ABI v267;
- reconstructed fixed-base mass matrix and bias from native Newton-Euler calls;
- joint actions, limits, effort bounds, link kinematics, and unilateral environment
  contact solved in generalized coordinates;
- analytical one-link and independently checked two-link fixtures;
- fixed-base reaction/work receipts and applicable invariances.

The original floating-base requirement is not removed from the project. It becomes
the mandatory next gate, Round 622, using a (6+n) mass matrix and coupled contact
solve. Round 621 may not claim floating-base dynamics, momentum closure, legged-base
support, or aerial-contact behavior.

## Scientific consequence

This amendment prevents a weaker prescribed-acceleration composition from being
reported as forward dynamics. Percentage credit for floating-base robotics remains
zero until Round 622 is implemented and verified.
