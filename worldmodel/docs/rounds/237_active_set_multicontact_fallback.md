# Round 237: Active-Set Multi-Contact Fallback

Result: **FAIL**, 9/10 gates.

A bounded active-set solver enumerates every separation/stick/positive-slip/
negative-slip assignment through three planar contacts (`4^3=64` modes; frozen
budget 256). It independently repairs the one unsupported case in Round 236, so
all 180 replayed mode-population problems now return certified impulses. The
fallback activates once under the normal adaptive policy.

Across 480 comparisons, active-set impulses agree with tightly converged projected
solutions within `2.9381e-12`. Maximum active-set feasibility residual is
`8.88e-16`; maximum contact objective is zero. Tangential reflection is exact,
contact-permutation error is `4.57e-17`, mode selection is deterministic, and
enumeration accounting is exact. Over-budget and numerically infeasible requests
return no impulse.

The sole failed gate requires all 80 deliberately weak-policy cases to recover
specifically through the fallback. In fact, every case is accepted, but 20 attain
an identical consecutive primary solution within the tiny tolerance and therefore
correctly remain on the primary route; 60 invoke the fallback. Consequently the
support goal is achieved on this population, but the preregistered route-specific
claim is not. The historical gate is preserved rather than reinterpreted.

The fallback is exponential and bounded to small graphs. It does not establish
scalable large-contact solving, exact floating-point error bounds, continuous-box
reachability, persistent feedback, real-time operation, hardware safety, or
execution authority.
