# Round 191 - Causal Disagreement Localization Plan

## Scientific question

Where do a shadow candidate and its incumbent disagree about intervention
effects, and does the candidate preserve the observed physical direction of
those effects?

## Estimands

For matched pre-intervention state `s`, intervention `a -> a + delta`, and
physical outcome `y`, define

`tau = y(do(a + delta)) - y(do(a))`.

For model `m`, define resolution-normalized clipped effect error

`e_m = min(|tau_m - tau_observed| / epsilon_y, 1)`.

The paired comparison is `d = e_candidate - e_incumbent`, bounded in `[-1,1]`.
For `K` mechanisms and family-wise error `alpha`, each mechanism must satisfy

`mean(d) + sqrt(2 log(K / alpha) / n) <= 0`.

No pooled result may replace a failed mechanism. When the observed effect is at
least one resolution unit from zero, the candidate must also preserve its sign.

## Physical and causal contracts

Each pair binds a pre-intervention state digest, intervention name and SI unit,
outcome name and SI unit, nonzero intervention magnitude, empirical outcome
resolution, baseline/intervention predictions, and baseline/intervention
observations. Exactly the declared intervention field may differ. Pair and
dataset identities are content-derived.

## Scope boundary

This round localizes analytical disagreement for contact impulse, friction,
inertia, and boundary-constraint mechanisms. It does not prove that an
intervention is physically realizable, unconfounded in real data, or safe to
execute. It grants no action-selection, activation, command, simulation,
hardware, or deployment authority.
