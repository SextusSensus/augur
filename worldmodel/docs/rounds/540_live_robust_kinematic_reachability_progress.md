# Round 540 live robust kinematic reachability: sealed evidence

Round 540 is sealed.

ABI v203 introduces an explicit future motion horizon rather than misusing ABI v201
historical command age. For every direct ABI v202 position or velocity relation, it
evaluates the exact interval hull of the constant acceleration required to reach the
body-coordinate target. Position channels also bind the matching current velocity
interval and transform it using the exact ABI v202 sign and scale.

The theorem is pointwise robust: every state in the declared interval has a
state-dependent constant acceleration satisfying the endpoint equation. Exact limit
equality and zero-displacement with zero limits pass. Missing evidence/policy and
speed/acceleration failures abstain distinctly; malformed inputs reject atomically.

Complete suites pass 223/223 on Windows and 224/224 on Ubuntu 24.04 Linux. Independent
installed consumers report ABI v203; all 202 installed headers match source. The
certificate covers only modeled kinematic channels and grants no overall-action,
dynamics, collision, controller, hardware, safety, or execution authority.
