# Round 310: extent-derived rotation-state estimation

## Result

**FAIL — 6/10 sealed gates. Rotation-state promotion is withheld.**

Final constant-angular-velocity errors are small, covariance grows during
occlusion and contracts on reacquisition, degenerate shapes abstain, replay and
tensor reconstruction pass, retirement is exact, and outputs remain nongranting.

The symmetry model is wrong for distinct axes. Twenty-four proper signed
permutations preserve an unlabeled coordinate box, but permutations do not
preserve an ellipsoid once unequal eigenvalues label long, middle, and short
axes. Permitting them causes `1.57 rad` orientation jumps, `0.372 rad/s` transient
velocity error, and frame-representation inconsistency. Ordered distinct axes
permit only four proper sign flips.

The collision fixture is also invalid: it estimates a 90-degree transition and
then evaluates safety from the post-transition orientation, where both rotating
and frozen models are already unsafe. The corrected fixture must infer velocity
from `-90° -> 0°` and evaluate the next `0° -> 90°` sweep.

Round 311 will correct both issues and preserve this negative evidence.
