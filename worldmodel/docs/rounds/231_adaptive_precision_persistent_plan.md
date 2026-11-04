# Round 231 Plan: Adaptive-Precision Persistent Contact

Wrap each persistent transition in a frozen residual ladder
`{1e-8,1e-10,1e-12,1e-14}`. Solve successively and stop only when two consecutive
accepted next states and impulses differ by at most `2e-10`, while the finer solve
has gap, complementarity, and momentum residuals at most `2e-10`. Charge and report
all refinement matrix terms. If the ladder ends without certification, expose no
next state.

Repeat Round 230's static/support, stick/slip, lift, zero-friction, 200-step,
momentum, timestep, reflection, replay, invalid-input, and exhaustion gates without
loosening them. Require at least one coarse solve to be refined, certified static
errors at most `2e-10`, deterministic tolerance selection, exact cumulative work,
and no-state precision failure.

This certifies numerical state convergence for the analytical chain; it does not
prove arbitrary conditioning, wall-clock real-time feasibility, sensing, control,
simulator parity, hardware safety, or deployment authority.
