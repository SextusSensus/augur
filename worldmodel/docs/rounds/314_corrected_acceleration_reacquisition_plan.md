# Round 314 preregistration: corrected acceleration reacquisition and collision

Preserve Round 313 negative evidence. Add `observed_velocity_streak` to each
acceleration state. Reset it during occlusion. The first post-occlusion velocity
must report `insufficient_acceleration_reacquisition_history`, retain/grow
acceleration covariance, and seed the new finite-difference baseline. Only the
second consecutive post-occlusion velocity may update acceleration and contract
its covariance.

Replay all passing Round 313 gates. Replace the collision trajectory with current
endpoint angular velocity `80 rad/s` and angular acceleration `14000 rad/s²` over
`0.01 s`: the constant-velocity model rotates `0.8 rad` and remains safe, while
the accelerated model rotates approximately `1.5 rad` and must reject the sweep.
Generate the three prior orientations consistently from the same quadratic angle
law and require acceleration error below `300 rad/s²`.

Passing establishes constant-angular-acceleration estimation with explicit
post-occlusion derivative observability. It does not establish jerk, arbitrary
rotational dynamics, partial views, deforming objects, hardware safety, or
authority.
