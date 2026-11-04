# Round 212: Sustained Unilateral Contact Under Forcing

Result: **PASS**, 11/11 gates.

Free acceleration is learned from 1,800 source transitions, then recursively
projected onto a unilateral plane over 360 held-out episodes with disjoint mass,
gravity, and step-size values. Projected state RMSE is `4.38e-15`, versus
`3.878` without projection and `0.1324` for persistence.

Minimum gap and impulse are zero. Maximum gap-impulse product, discrete momentum
residual, and support-impulse error are `5.23e-18`, `1.33e-15`, and `1.11e-15`.
Static downward-loaded contact remains exactly at rest for steps `0.04`, `0.02`,
and `0.01` seconds. Raising force from 2 N to 20 N causes lift-off and increases
terminal height from zero to `2.695 m`. Unprojected dynamics penetrates the plane.

This is an analytical single point mass. It does not cover friction, deformation,
restitution impacts, coupled sustained contact, sensors, simulation transfer,
hardware, or deployment authority.
