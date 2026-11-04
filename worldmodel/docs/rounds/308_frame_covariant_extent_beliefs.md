# Round 308: frame-covariant ellipsoid extent beliefs

## Result

**PASS — 10/10 sealed gates. Estimated ellipsoid extent beliefs are accepted.**

Noncontact point observations now produce persistent symmetric positive-definite
extent tensors `E=R diag(a^2) R^T`. Log-Euclidean fusion preserves SPD geometry;
uncertainty grows during occlusion and contracts on reacquisition. Two identities
survive shuffled observations and bounded occlusion, with exact retirement.

Across 30 frames, spectral tensor error is `6.73696e-6 m^2` and maximum semi-axis
error is `0.000153213 m`. Rigid-frame center and tensor errors are `1.11e-16` and
`2.78e-17`. Derived orientation/axes reconstruct the authoritative tensor to
`1.30e-18`, avoiding claims about arbitrary eigenvector signs.

The estimated near-object extent directly drives Round 307 safety action
`moderate`; no center, orientation, or axes are hand-authored at that boundary.
All outputs remain nongranting.

This accepts the declared symmetric point-sampling model. Raw sensing, partial-
view identifiability, arbitrary shapes, rotating dynamics, crowded association,
hardware safety, and execution authority remain open.
