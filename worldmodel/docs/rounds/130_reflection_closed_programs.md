# Round 130: Reflection-Closed Program Suite

Date: 2026-08-09  
Result: **accepted structural result; 7/7 gates passed**  
Evidence: `data/round-130-reflection-closed-programs.json`

Round 130 preserves all twelve original programs byte-for-byte and adds exact
reflections of the three unpaired programs. The resulting fifteen-program suite
is `100%` closed under lateral reflection.

On nine matched held-out-friction state-goal pairs, comparable old-library
selection equivariance is `50.0%`; expanded-library equivariance is `44.44%`.
Thus missing candidates were a real contract defect but not the full ranking
failure. The unchanged model has reflection RMSE `0.13272` on the expanded
suite. The next intervention must enforce or learn physical-model equivariance
under source authority constraints before controller execution.
