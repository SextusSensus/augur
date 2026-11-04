# Round 306: noncontact obstacle-belief tracking

## Result

**PASS — 10/10 sealed gates. Persistent spherical obstacle beliefs are accepted.**

A constant-velocity Gaussian tracker now estimates obstacle center, velocity,
covariance, and spherical extent from noncontact detections. Two persistent
identities survive shuffled inputs and two-frame occlusions. Covariance grows
while evidence is absent and contracts after reacquisition; tracks retire
exactly after the declared missed-frame horizon.

Across 30 sealed frames, maximum final errors are `0.00213464 m` center,
`0.00657519 m/s` velocity, and `0.000536469 m` radius. Detection reversal replays
exactly. Rigid-frame mean and covariance errors are `3.19e-16` and `5.42e-20`.

Emitted beliefs match the accepted swept-volume contract directly. A tracked
near obstacle changes the physical safety proposal to `moderate` without manual
center, velocity, covariance, or radius input. All outputs remain nongranting.

This accepts the declared spherical observation/tracking model only. Raw sensor
drivers, arbitrary association, non-spherical shape inference, long occlusion
recovery, semantic classes, hardware safety, and execution authority remain open.
