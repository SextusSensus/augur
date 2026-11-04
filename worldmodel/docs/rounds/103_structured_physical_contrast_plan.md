# Round 103 Plan: Structured Physical Contrast

Date preregistered: 2026-08-09  
Status: bases, grid, selection, and gates frozen; no fit or external audit evaluated

## Physical basis

Round 102 showed that the 244-coordinate absolute-outcome expansion overfits
local sibling effects. Pure state and mechanism terms cancel in a matched pair;
only action descriptors and their state/mechanism interactions can identify a
contrast. Round 103 converts the seven commanded actions to SI velocity vectors
and integrates them over the fixed `0.20 s` step.

Three nested bases are preregistered:

1. `impulse`: net and time-weighted commanded displacement, positive/reverse
   longitudinal motion, lateral travel, and squared command effort;
2. `temporal`: the impulse basis plus the first four ordered two-dimensional
   command displacements and early/late summaries;
3. `contact`: the temporal basis plus approach, separation, and tangential-motion
   summaries computed relative to the observed robot-object direction.

State conditioning consists only of interactions between relative pose/velocity
and selected action summaries. Mechanism conditioning consists only of
interactions between the six previously identified, named probe coordinates and
the same summaries. Goals and oracle outcomes are excluded from features.

## Frozen experiment

Reuse the exact Round 99 branches, Round 101 absolute checkpoint, all 7,920
source sibling pairs, Round 102 antisymmetric/integrable residual loss, and the
same physical and ranking gates. Cross three bases, ridge `{1,10,100}`, and
absolute consistency weight `{0.1,1}` for eighteen candidates. Candidate
feasibility requires source physical error at most `0.50` and both paired state
and mechanism ablation degradation at least `10%`.

Among feasible candidates minimize worst whole-friction ranking regret, source
regret, physical error, basis order, absolute weight, then ridge. An empty set
rejects. The untouched interpolation role is opened only after freezing.

Passing authorizes only offline four-step local physical-effect prediction and
analytic ranking in the matched planar simulator. Closed-loop control, safety,
hardware, general robotics, and deployment remain unproven.
