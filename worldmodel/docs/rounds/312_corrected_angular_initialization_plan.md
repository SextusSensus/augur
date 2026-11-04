# Round 312 preregistration: corrected angular-state initialization

Preserve Round 311 negative evidence. Add an explicit count of identifiable
orientation observations. The first observation initializes orientation and
axis labels but provides no angular-velocity measurement; it must leave prior
angular covariance uncontracted. Starting with the second observation, compute
the finite-difference `SO(3)` logarithm and perform the covariance-weighted
angular update.

Replay every passing Round 311 gate. Require the `-90° -> 0°` pair to estimate
the fast angular velocity within `2 rad/s`, frozen geometry to permit the next
interval, and estimated rotating geometry to abstain for the `0° -> 90°` sweep.
Also verify that an isolated single orientation reports
`insufficient_angular_history` and never claims a measured angular velocity.

Passing establishes ordered-triaxial constant-angular-velocity estimation after
two identifiable observations. It does not establish angular acceleration,
degenerate-shape orientation, partial views, deforming objects, hardware safety,
or authority.
