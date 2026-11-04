# Round 274 Plan: Free-Stage Normal Reduction

Round 273 remains negative because its reduction compares different temporal
stages. Round 274 preregisters an evidence-only repair. Do not modify
`src/persistent_normal_moreau_step.py`; record its SHA-256 and replay Round 273 at
9/10.

For each of 500 new dynamic body-body populations with zero gaps, external forces,
body torques, full SPD inertia, and nonzero angular velocity:

1. run the unchanged Moreau step and read `q_free`;
2. construct reference bodies with the same poses and `q_free` velocities;
3. apply Round 265 with restitution zero to the same contact graph;
4. compare normal impulse, post generalized velocity, mobility, and contact-stage
   energy.

Also require a spherical/zero-gyro subpopulation to reduce directly from the
initial state, explicit verification of the free-stage external/gyroscopic update,
contact/body/world equivariance, exact mode accounting, replay, source hash,
historical negative preservation, and nongranting authority.

Tangential integration, changing-J geometry, higher-order nonsmooth integration,
CCD, hardware safety, and execution authority remain outside scope.
