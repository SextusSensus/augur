# Round 545 live inverse-dynamics input assembly: sealed evidence

Round 545 is sealed. ABI v208 binds ABI v207 acceleration laws, ABI v202 action/state
semantics, ABI v196 current joint state, and a content-addressed fixed-base rigid-tree
manifest into complete ABI v9 recursive Newton-Euler inputs. Every active joint must
have unique position, velocity, action, witness, body, joint, and entity evidence.
Missing state is rejected rather than replaced with zero.

Position applies the declared dynamics offset; velocity and acceleration correctly
exclude it. Acceleration crosses action and dynamics coordinates by the exact factor
`(s_d k_d)/(s_t k_t)`. Revolute and prismatic dimensions are checked independently.
The assembled input is submitted to ABI v9 for structural acceptance, but its effort
results are discarded and no effort claim is published.

The harness covers revolute, prismatic, fixed, serial/branched, gravity, external
wrench, negative and nonunit transforms, nonzero offsets, robot/virtual targets,
coordinated body/action/state permutations, 200 generated state/transform equations,
missing and duplicate evidence, malformed physical models, stale lineage, aliasing,
and byte determinism.

Windows passes 233/233 and GCC 13.3 on Ubuntu 24.04 passes 234/234. Independent
installed consumers report ABI v208 on both platforms, and all 207 installed headers
match source. Header SHA-256 is
`9056F0968BEC7D0DD0FF4F51244AE37374A694454BB0F7BB1BED226B4D0333A8`.
