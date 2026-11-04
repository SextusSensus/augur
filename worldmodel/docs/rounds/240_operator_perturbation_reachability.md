# Round 240: Operator-Perturbation Reachability

Result: **FAIL**, 9/10 gates.

The mathematical extension succeeds. Symmetric elementwise intervals for the
effective contact operator are certified positive definite using a Weyl lower
bound, then combined with demand and friction perturbations in the active-mode
Neumann certificate. The resulting impulse and contact-velocity hulls preserve
the selected mode over every supported box.

All 90 boxes through three contacts certify after 91 attempts; 59 contain slip
modes. Every one of 1,920 exhaustive joint operator/demand/friction corners for
one contact and 20,070 sampled symmetric multi-contact interiors is contained,
positive definite, and mode-consistent. Point error is `1.12e-16`. Every Round 239
zero-operator-radius hull is included, and widening uncertainty never reduces the
reported radius.

Maximum operator norm bound is `1.720e-4`, minimum certified SPD margin `1.49997`,
maximum contraction factor `1.628e-4`, maximum impulse radius `1.599e-4 N s`, and
minimum mode margin `2.648e-4`. Reflection error is zero and permutation error
`6.94e-18`. Deliberate SPD, contraction, and mode-boundary failures return no hull.

The sole failed gate is a contract-taxonomy mismatch. It expects an all-zero,
well-shaped symmetric operator interval to raise as malformed. The implementation
instead evaluates its physical support, returns `abstained_spd_margin`, and exposes
no hull. Replay remains deterministic and every certificate nongranting. Therefore
the scientific operator certificate is supported, but the preregistered invalid-
input behavior is not.

This does not infer physically correlated operators from robot parameters, cross
contact modes, cover persistent feedback, establish real-time operation, hardware
safety, or execution authority.
