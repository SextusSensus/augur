# Round 255 Plan: Expansion-Backed Lie-Group Pose

Round 254 remains 9/10 because one Kahan correction misses the 100,000-step
mixed-scale oracle threshold. Round 255 preregisters a streaming non-overlapping
floating expansion per Cartesian coordinate.

To add scalar `x` to ordered partials, combine it with every partial `y`, swapping
so `|x|>=|y|`, then compute `hi=x+y` and the exact roundoff
`lo=y-(hi-x)`. Retain every nonzero `lo` and continue with `x=hi`. The resulting
partials preserve multiple low-order components. Expose
`position=math.fsum(partials)` while retaining the partials as causal state.

Reuse the Round 253 SO(3) exponential unchanged. Preregister both previous failed
sequences at their unchanged `2e-13` thresholds, strict improvement over Kahan on
the Round 254 sequence, an additional 50,000-step adversarial dynamic-range
`math.fsum` oracle, expansion lengths bounded by 64 components, manifold
preservation, analytic reductions, frame equivariance, deterministic replay and
nonmutation, malformed-expansion refusal, explicit provenance, and nongranting
authority. Prior rounds remain historically unchanged. Spatial wrench dynamics,
collision detection, action selection, and hardware remain unsupported.
