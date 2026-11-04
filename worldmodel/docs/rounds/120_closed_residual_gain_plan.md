# Round 120 Plan: Closed Residual-Gain Calibration

Date preregistered: 2026-08-09  
Status: gain grid, source selection, recursion, and gates frozen

Round 120 freezes the Round 118 inertial transition, Round 119 trajectories and
closed recursion, and every authority threshold. It scales only the learned
correction `r` in `prediction = inertial_baseline + gain * r`. The exact inertial
term is never scaled or refit.

Gains `{0.5,0.75,1,1.25,1.5}` are evaluated using closed source trajectories
only. A candidate is feasible when physical error is at most `0.50` and ranking
regret at most `0.15` independently at depths 4, 8, and 10. Select by worst-depth
source regret, then worst-depth physical error, distance from gain one, and gain.

After freezing the gain, evaluate held-out velocity, held-out friction, and joint
held-out partitions exactly once. Every external depth must retain physical
error at most `0.50`, regret at most `0.15`, and Spearman at least `0.40`.
Goals, costs, rewards, rankings, simulator outcomes, and terminal truth remain
forbidden inference fields. Passing accepts bounded calibrated closed prediction,
not controller, hardware, safety, or deployment authority.
