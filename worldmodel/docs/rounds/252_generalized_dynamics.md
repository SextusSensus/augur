# Round 252: Causal Generalized Dynamics Transition

Result: **PASS**, 10/10 gates.

The model can now advance Euclidean generalized mechanical state. Applied force
and contact impulse form `p=dt tau+J^T lambda`; full SPD inertia maps this to a
velocity jump, and semi-implicit Euler advances position. The transition records
the applied evidence, momentum increment, kinetic energies, discrete work, and
identity residual.

Zero-input and constant-force analytic trajectories pass, as does the pure
contact-impulse jump. Across 500 random transitions through nine generalized
coordinates and twelve contact rows, maximum momentum residual is `2.80e-14` and
maximum discrete kinetic-identity residual is `2.42e-13`. Orthogonal coordinate
error is `1.60e-14`; contact-permutation error is `8.88e-16`. Replay,
nonmutation, refusal, and nongranting behavior pass.

Generalized position is Euclidean in this round. SO(3)/SE(3) configuration
integration, collision detection, learned dynamics, action selection, hardware
safety, and execution authority remain unsupported.
