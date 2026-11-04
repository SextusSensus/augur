# Round 589 polyhedral force-closure grasp certificate: sealed progress

Status: sealed on 2026-08-17

The first force-aware 3D grasp primitive is now implemented. For each oriented point
contact it constructs an inscribed regular polyhedral Coulomb cone, maps every force
ray to a dimensionless spatial wrench using the object COM and characteristic length,
and certifies force closure only when the grasp matrix has rank six and the max-min
positive-span linear program has a strictly positive margin.

The nominal tetrahedral grasp has 32 primitive wrenches, rank six, margin
`0.031249999999999997`, and certificate `8ce480485f476c07`. Gravity and a combined
force/torque case require maximum contact-cap utilizations `0.20536142810444752` and
`0.16858618646141343`. Rotation, translation, geometry/length scaling, contact
permutation, and replay preserve the certified quantities within tolerance.

Frictionless, two-contact rank-deficient, insufficient-cap, and excessive-torque
counterexamples fail. Nine malformed geometry/frame/friction/cap/resolution controls
fail closed. The certificate explicitly says it applies to an inscribed polyhedral
cone, not the exact circular Coulomb cone, and grants no attachment or execution.

Score change: robot physics 60% -> 63% (+0.36 weighted), multi-object/contact dynamics
30% -> 35% (+0.50), and verification 89% -> 90% (+0.07). Overall moves from 56.99%
to **57.92%** (public shorthand 58%). Training remains 2%.

This round proves static grasp-wrench mathematics. Controller attachment gating,
dynamic grasp stability, collision checking, tactile estimation, and hardware remain.

## Verification disclosure

The focused Round 589 harness and Round 222 friction-cone solver pass. Two older,
unchanged planner baselines are not green in the current worktree: Round 293 passes
8/10 gates and Round 295 passes 9/10. Their failures concern long-horizon beam choice/
complexity and nominal-versus-robust sequence distinction; Round 589 imports or
modifies neither planner. They are disclosed as existing unresolved evidence and are
not counted as Round 589 regressions or repaired by this certificate.
