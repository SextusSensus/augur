# Round 395 preregistration: dynamic envelope coupling

## Objective

Couple the ABI v58 temporal channel envelope back to bounded robot dynamics so an
embodiment proposal must satisfy both kinematic timing and conservative generalized-force
requirements before it remains admissible.

## Mathematical contract

For bounded state/parameter sets and the ABI v58 acceleration envelope, enclose

`tau = M(q) qdd + C(q, qd) qd + g(q) + tau_contact + tau_disturbance`.

Every generalized-force interval must lie inside the corresponding continuous actuator
limit interval. The implementation must identify which terms are supplied, derived, or
unmodelled; an omitted physical term cannot silently default to zero.

## Gates

1. replay and byte-bind ABI v58;
2. bind dynamics model, parameter set, state sample, embodiment, axes, units, and
   provenance;
3. propagate interval mass, bias, gravity, contact, and disturbance terms;
4. require explicit presence/absence declarations for every force term;
5. enforce dimension, symmetry, positive-definiteness evidence, and unit compatibility;
6. require one unique continuous-force limit per mapped channel;
7. accept complete containment and abstain on partial or full force-limit escape;
8. reject malformed, nonfinite, incomplete, duplicate, or identity-mismatched evidence;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose dependency, interval overestimation, dynamics fidelity, and hardware limits.

## Claim boundary

Passing will establish conservative compatibility with a supplied bounded dynamics model.
It will not prove that the model matches the robot, guarantee closed-loop stability or
tracking, validate impacts beyond declared contact bounds, communicate with hardware,
approve execution, or issue a command.
