# Round 117 Plan: Depth-Balanced Phase-Aware Transition

Date preregistered: 2026-08-09  
Status: representation, candidates, splits, and gates frozen; no fit evaluated

Round 117 trains one shared physical transition model on true simulator states
at program depths 0, 4, and 8. Each depth contributes the same number of source
rows. Targets are local next-chunk object displacement, terminal velocity, and
chunk impulse for horizons 4, 4, and 2 respectively.

The strict payload adds `valid_chunk_length` to the existing goal-independent
state, action, and mechanism fields. Its feature map combines the accepted
contact-time physical basis with normalized progress, progress squared, chunk
length, progress–length interaction, and their multiplicative interactions with
the physical basis. A learned correction is placed around the frozen accepted
Round 113 predictor. Goals, costs, rewards, rankings, terminal truths, and
simulator state remain forbidden inference inputs.

Four candidates cross ridge `{10,100}` and absolute-consistency weight
`{0.1,1}`. Whole-friction source folds select by worst per-depth ranking regret,
then worst per-depth physical error, aggregate regret, aggregate error, absolute
weight, and ridge. Every depth is equally represented; no external partition is
read during selection.

Teacher-forced predictions are converted to cumulative terminal outcomes using
the true prior displacement and impulse, exactly as in Round 116. Physical error,
ranking regret, and rank correlation must pass independently at terminal depths
4, 8, and 10 on source, held-out velocity, held-out friction, and joint held-out
partitions. Passing accepts only teacher-forced phase-aware transition authority.
Closed recursion and controller execution remain locked.
