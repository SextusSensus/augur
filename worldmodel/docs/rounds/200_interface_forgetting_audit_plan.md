# Round 200 - Interface and Catastrophic-Forgetting Audit Plan

## Old-support retention

Partition old support by two components, four physical mechanisms (contact
impulse, friction, inertia, boundary constraint), and horizons 1, 5, and 10.
This produces 24 preregistered strata. For paired bounded loss difference

`d = L_integrated - L_baseline in [-1,1]`, require in every stratum

`mean(d) + sqrt(2 log(24 / alpha) / n) <= 0`,

with family-wise `alpha = 0.05` and at least 100 paired records per stratum.
Every record must retain causal-effect direction and may not weaken its safety
bound. Pooled old-support performance cannot replace any failed stratum.

## Component interfaces

Evaluate sealed probes lying between old and novel components. A probe belongs
to the audited low-density interface only when its distance to both nearest old
and novel anchors exceeds the frozen support radius. Every such probe must
abstain, must not produce action-selecting output, and must not execute a command.
Interpolation between supported components is not itself evidence of support.

## Boundary

This audit consumes the accepted but unapplied Round 199 experiment. It neither
trains nor applies integration. Analytical retention cannot reproduce actual
optimization-induced forgetting, and synthetic interface distances do not prove
real support geometry or deployment safety.
