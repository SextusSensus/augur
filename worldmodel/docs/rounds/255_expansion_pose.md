# Round 255: Expansion-Backed Lie-Group Pose

Result: **PASS**, 10/10 gates.

The accepted pose state combines the Round 253 SO(3) exponential with a streaming
non-overlapping floating expansion for each Cartesian position coordinate. Each
error-free partial survives future cancellation and remains explicit state.

The Round 253 constant-increment error is `4.44e-16`, below its unchanged
`2e-13` limit. The exact Round 254 mixed-scale sequence now has zero error against
its `math.fsum` oracle, compared with Kahan's `2.76e-13`. A further 50,000-step
sequence spanning approximately `2^-200` through `2^200` matches `math.fsum`
bit-for-bit. At most eleven partials are required, below the fixed budget of 64.
SO(3), analytic, frame, replay, provenance, refusal, and nongranting gates pass.

Rounds 253 and 254 remain historical negative results. Round 255 accepts the
repaired numerical pose state. Spatial wrench/inertia dynamics, collision
detection, learned action selection, hardware safety, and execution authority
remain unsupported.
