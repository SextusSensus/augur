# Round 244: Spatial Kinematic Jacobians

Result: **PASS**, 10/10 gates.

Interval rigid-transform propagation now derives six-dimensional geometric
Jacobians for serial chains mixing revolute and prismatic joints. Each joint uses a
fixed principal local axis. Revolute transforms use exact scalar sine/cosine ranges;
prismatic transforms use bounded displacement. Bounded local link translations
propagate world joint axes, origins, and endpoint positions.

For contact endpoint `p` and joint `k<=p`, revolute columns are
`[z_k cross (p-o_k); z_k]`; prismatic columns are `[z_k; 0]`. Later joints have
exact zero columns. Contacts produce six-row `(linear xyz, angular xyz)` blocks.

All 100 mixed-joint boxes contain every one of 20,100 sampled spatial chains and
800 explicit pose corners. Maximum point-Jacobian error is `4.44e-16`; full-period
rotation extrema, causal zero structure, widening monotonicity, and contact
permutation pass, with zero permutation error. Invalid axes and duplicate contacts
refuse. Provenance/replay are deterministic and outputs nongranting.

This certifies spatial kinematics only. Principal local axes are fixed; arbitrary
screw axes, branched/closed chains, uncertain contact frames, spatial contact
cones/dynamics, hardware safety, and execution authority remain unsupported.
