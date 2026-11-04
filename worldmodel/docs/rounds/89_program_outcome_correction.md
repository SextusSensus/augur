# Round 89: Program-Outcome Correction

Date: 2026-08-09  
Result: **rejected (6/10 gates passed)**  
Evidence: `data/round-89-program-outcome-correction.json`

## Model

Round 89 trains a goal-independent terminal physical-outcome correction from
360 source episodes and evaluates 216 untouched episodes. Inputs are frozen
closed-rollout terminal summaries, initial observable geometry, a 16-coordinate
causal latent, and an 11-coordinate aggregate program descriptor. Targets are
terminal displacement, terminal velocity, and cumulative impulse. Goals and
oracle costs never enter the model.

Ridge `100` wins complete-friction source validation. The corrected physical
outcomes are passed through the unchanged Round 88 objective for ranking.

## Results

- source tie-aware agreement: `65.83%`;
- source normalized regret: `0.170` (fails `0.15`);
- untouched tie-aware agreement: `56.94%`;
- untouched normalized regret: `0.231` (fails `0.15`);
- untouched Spearman rho: `0.153` (fails `0.40`);
- untouched regret improvement over direct Round 88 costs: `30.33%`;
- outcome error increase without latent: `5.47%` (fails `10%`).

No source confidence threshold is feasible because the regret constraint fails.
The diagnostic threshold is zero. Lineage, schema, source isolation, direct-
cost improvement, oracle isolation, and reproducibility pass.

## Interpretation

Learning physical terminal outcomes is materially better than using raw closed
rollouts for cost ranking, but the model still fails ordering authority. The
aggregate program descriptor records action frequencies, net command, effort,
and switch rate while discarding exact temporal order. Programs with similar
aggregates can have different contact histories and terminal outcomes. The
causal latent contribution is real but below its preregistered dependence bar.

## Decision and next step

Round 89 accepts **no program-outcome ranking authority**. The next experiment
should encode the complete ordered ten-action program, model contact/impulse
history separately from terminal state, and use a robust source-derived cost-
range floor for near-tie and confidence normalization. Whole-friction and
untouched gates remain mandatory.
