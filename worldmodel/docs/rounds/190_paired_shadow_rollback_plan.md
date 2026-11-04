# Round 190 - Paired Shadow Evaluation and Rollback Plan

## Question

Can a Round 189 shadow candidate demonstrate non-inferiority to its suspended
incumbent across declared physical regimes, on identical trajectories, while
remaining unable to affect action selection?

## Preregistered mathematical test

For trajectory `i` in regime `r`, define the bounded paired loss difference

`d_(r,i) = L_candidate(r,i) - L_incumbent(r,i)`, with `d in [-1, 1]`.

For `K` declared regimes and family-wise error `alpha`, use the one-sided
Hoeffding upper bound

`U_r = mean(d_r) + sqrt(2 log(K/alpha) / n_r)`.

The factor follows from a variable with range width two. Shadow
non-inferiority requires `U_r <= 0` independently for every regime, at least
100 paired trajectories per regime, exact action and trajectory pairing, and
no weakening of any conservative safety bound. No pooled result may substitute
for a failed regime.

## Rollback qualification

A separate rollback authority must bind the incumbent and candidate artifact
hashes, reproduce the incumbent digest in a restoration drill, and remain below
a preregistered recovery-time objective. Qualification records recoverability;
it does not execute rollback or authorize activation.

## Authority boundary

The evaluator must differ from the Round 189 promoter, and the rollback
qualifier must differ from both. Shadow records must state that candidate output
was not action-selecting and no command was executed. Evaluation and rollback
qualification grant no runtime, simulation, hardware, or physical authority.
