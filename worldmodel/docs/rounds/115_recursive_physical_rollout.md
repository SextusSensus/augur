# Round 115: Recursive Physical Program Rollout

Date: 2026-08-09  
Result: **rejected; 8/11 gates passed**  
Evidence: `data/round-115-recursive-physical-rollout.json`

Round 115 recursively composed the accepted four-action physical predictor over
the complete remaining action budget. Model-predicted object displacement and
velocity became the next chunk's state; commanded robot motion updated relative
geometry analytically; predicted impulse accumulated nonnegatively. Goals and
costs remained outside physical inference. Exact one-, two-, and three-chunk
coverage, initialization, supervised dispatch, bounded energy, immutable
lineage, refusals, and independent-process reproducibility passed.

No source prefix was feasible. Prefix `2` had the lowest selection cost and was
retained diagnostically. Recursive rollout performed substantially worse than
local observed-state replanning:

| Partition | Recursive | Local | Stationary | Fixed | Idle |
|---|---:|---:|---:|---:|---:|
| Source mean cost | 0.65907 | 0.41311 | 0.41767 | 0.60246 | 0.65187 |
| Joint untouched mean cost | 0.63255 | 0.34600 | 0.35400 | 0.24090 | 0.64983 |

On source, recursive control was `59.54%` worse than local replanning and
`1.10%` worse than idle. Untouched, it was `82.82%` worse than local replanning
and `162.58%` worse than fixed, clearing only idle by `2.66%`. The recursive
policy selected `idle_constant` 2,012 times on source and 392 times untouched,
far more often than the local controller.

This falsifies direct self-composition of the one-branch model. Round 113 proved
prediction from observed states; it did not prove that the model's own predicted
states remain within its valid input distribution. No recursive or closed-loop
authority is accepted.

## Next falsifiable step

Run a paired temporal error audit over full ten-action programs. At chunk
boundaries compare:

1. teacher-forced prediction from the true simulator intermediate state;
2. closed prediction from the model's prior predicted state;
3. the same true terminal outcome.

Report physical error and candidate-ranking error after one, two, and three
chunks on source and untouched partitions. Do not train or tune during this
diagnostic. The result will determine whether the repair is closed-state
training, a longer-horizon transition representation, or both.
