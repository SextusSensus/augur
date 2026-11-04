# Round 216: Deadline-Aware Contact Solver

Result: **PASS**, 11/11 gates.

Calibration-only graph cases select SOR relaxation `omega=1.6`. An easy held-out
graph converges using 84,196 of 200,000 matrix terms. A hard cyclic graph uses
99,858 of a 100,000-term budget, remains at projected residual `0.07196`, and
returns `abstained_solver_budget` with no impulses or dual state. With a separate
20-million-term ceiling, the identical case converges after 5,405,796 terms at
residual `9.99e-11`.

All accepted constraints remain below `4.65e-10`. Term accounting is exact,
replay deterministic, invalid/sub-sweep budgets fail, and warm start reduces a
perturbed solve from 15,637 to 13,728 sweeps. This is a deterministic operation
budget, not wall-clock or real-time evidence; every result remains nongranting.
