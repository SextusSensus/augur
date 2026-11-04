# Round 126 Plan: Passive-Decay Transition

Date preregistered: 2026-08-09  
Status: **frozen before source candidate evaluation**

Round 126 replaces constant-velocity inertia only when every command in a chunk
has exactly zero velocity. The reference becomes exponential dissipation with
source-selected rate `lambda` in `{0,1,2,4,8,16} s^-1`. For all active chunks,
the Round 120 predictor must be bit-identical. The learned transition, residual
gain `0.75`, features, recursion, trajectories, partitions, metrics, and
thresholds remain frozen.

Each rate must first satisfy source all-program physical error `<=0.50` and
ranking regret `<=0.15` at depths 4, 8, and 10. Among feasible candidates,
select lowest worst-depth source idle physical error, then all-program regret,
all-program physical error, lower rate. Only then open held-out velocity,
friction, and joint partitions. Every external cell must retain physical error
`<=0.50`, regret `<=0.15`, and Spearman `>=0.40`.

Passing accepts a bounded dissipative closed predictor for the frozen simulator
slice. It does not reopen controller, hardware, or deployment authority.
