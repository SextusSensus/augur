# Round 114: Dynamic Receding-Horizon Execution

Date: 2026-08-09  
Result: **rejected; 9/10 gates passed**  
Evidence: `data/round-114-dynamic-receding-horizon.json`

Round 114 integrated the accepted Round 113 physical checkpoint with an
external dimensioned objective and the independent planar dispatch supervisor.
The model never received goals, costs, rewards, rankings, or oracle outcomes.
All 34,560 authoritative evaluation dispatches were supervised and permitted;
initial velocities were acknowledged before physics, energy remained bounded,
and independent-process reproducibility passed.

Prefix `2` was selected from three source-only candidates. Dynamic replanning
improved source realized cost by `1.09%` over stationary replanning, `31.43%`
over a one-shot fixed program, and `36.63%` over idle. On the untouched joint
velocity/friction population it improved `2.26%` over stationary and `46.76%`
over idle, but was **43.63% worse than the fixed program**. Therefore the frozen
untouched-realized-improvement gate failed.

| Partition | Dynamic | Stationary | Fixed | Idle |
|---|---:|---:|---:|---:|
| Source mean cost | 0.41311 | 0.41767 | 0.60246 | 0.65187 |
| Joint untouched mean cost | 0.34600 | 0.35400 | 0.24090 | 0.64983 |

The failure is a horizon-composition problem. The physical checkpoint predicts
four-action branches. At every replan, the controller evaluates only the first
four actions of each ten-action program and then restarts the program motif.
The fixed policy executes later corrective actions that the replanner never
values. This is not evidence against observed velocity—the dynamic policy beats
the zero-velocity policy in both populations—but it is evidence against greedy
four-step ranking as a ten-step controller.

No dynamic closed-loop advantage is accepted. Round 115 must recursively compose
the four-step physical model across the remaining action budget, including the
later actions of each candidate, while retaining the same objective separation,
supervisor, baselines, thresholds, and untouched population.
