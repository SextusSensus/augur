# Round 210: Conservation-Constrained Collision Dynamics

Result: **PASS**, 11/11 gates after one falsifying iteration.

The first run failed passivity because the tangential impulse sign was reversed;
the model added rather than removed relative tangential motion. The physical
equation was corrected without relaxing the gate.

The corrected source-only model evaluates on 1,600 cases whose masses,
restitution values, and friction values are all absent from 2,400 fit cases.
Joint velocity RMSE is `6.96e-13`, versus `0.3105` for direct state-delta ridge
and `0.4324` for persistence. Contact accuracy is 1.0. Maximum momentum,
restitution, cone, energy-creation, and Euclidean-equivariance residuals are
`4.97e-16`, `1.01e-11`, `0`, `0`, and `7.22e-16`. The unconstrained direct
ablation reaches momentum residual `0.6576`.

This supports the hybrid design principle: learn compact impulse factors and
construct state change through exact mechanics. It remains an analytical
instantaneous rigid-impact benchmark, not sustained/deformable contact,
PyBullet transfer, sensing, planning, hardware, or deployment evidence.
