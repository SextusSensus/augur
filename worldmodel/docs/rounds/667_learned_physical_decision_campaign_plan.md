# Round 667 — Learned Physical Decision Campaign

Status: **sealed at Gate 15; valid negative prediction-and-decision experiment**

Entry progress: **96.89%**.

Round 666 proved that the deterministic training and blind-evaluation pipeline works,
but it did not establish an accepted hybrid learned model. The hybrid passed eight of
nine frozen criteria and was substantially better than the analytic prior over one,
five, and ten steps. It failed the one-step learned-only comparison: normalized RMSE
was 0.232946 for the hybrid and 0.231930 for learned-only, a ratio of 1.004382 where
the frozen maximum was 0.99.

Round 667 is a new scientific campaign. It will not reinterpret Round 666, reuse its
opened calibration/held-out/stress roles as protected evidence, or tune and report on
the same targets. Round 666 may inform the new hypothesis, as any completed experiment
informs subsequent research, but all Round 667 acceptance claims require fresh,
precommitted targets.

## New hypothesis

The analytic prior is valuable for stable long-horizon rollout, but forcing a neural
network to express the complete residual at every state can introduce small one-step
bias. A learned, bounded residual gate should permit the model to use the analytical
transition where it is already accurate and apply learned correction where evidence
supports it. Multi-horizon training should penalize compounding rollout error directly.

The hypothesis is falsified unless the resulting hybrid:

1. beats the analytic prior at horizons 1, 5, and 10;
2. beats an equally trained learned-only model at horizon 1 without losing its
   long-horizon advantage;
3. demonstrates action dependence under a frozen action intervention;
4. provides calibrated uncertainty and abstention;
5. selects push-action sequences whose realized simulator outcomes improve over the
   analytic, learned-only, persistence, and random-choice baselines.

## Fresh protected population

Before collection, simulator seeds will be assigned to roles:

- 192 fresh training episodes;
- 48 fresh calibration episodes;
- 64 fresh prediction held-out episodes;
- 64 fresh decision held-out scenes;
- 32 fresh input-extreme stress episodes.

No image or video input is introduced. Observations remain typed physical states,
actions, contacts, goals, and timestamps. Decision evaluation will enumerate a frozen
set of candidate action sequences per scene, ask each model to rank them, then use the
pinned simulator only as the independent outcome oracle after selections are fixed.

## Model comparison

The campaign will compare:

- bounded-gated analytic-residual hybrid;
- ungated residual hybrid;
- learned-only transition model;
- state-only ablation;
- train-only linear residual;
- analytic prior;
- persistence;
- action-permuted hybrid;
- random candidate selection for the decision task.

Model parameter budgets, optimizer updates, multi-horizon weights, gate regularization,
candidate actions, goal costs, collision/contact constraints, uncertainty method, and
all acceptance thresholds must be frozen before protected targets are opened.

## Claim boundary

Passing Round 667 would establish learned simulated physical-prediction and
decision-selection evidence for the pinned Panda push domain. It would not establish
camera perception, unrestricted environmental understanding, real-robot control,
independent physical safety, or deployment approval. Those remain later gates.

## Evidence progress

- Gate 1 froze the new hypothesis, required ablations, fresh-role sizes, and the
  model-based decision task. It preserved the Round 666 negative verdict.
- Gate 2 assigned seeds 667000–667399 exactly once across all five roles before any
  simulator call. Role reassignment is now forbidden.
- Gate 3 collected 400 structured nonvisual episodes and 25,600 transitions. All 400
  episodes contained contact and exceeded the movement threshold. A full independent
  recollection produced a byte-identical 1,921,053-byte archive. Calibration,
  prediction-held-out, decision-held-out, and stress targets remain unopened.
- Gate 4 materialized 12,288 train transitions, input-only windows for protected
  prediction roles, cryptographic target commitments, and 64 decision scenes with
  nine frozen ten-step candidate action sequences. Decision outcomes were not run.
- Gate 5 identified the six-parameter analytical transition backbone exclusively from
  the 192-episode training role. No protected-role artifact was read.
- Gate 6 froze the bounded scalar residual gate, ungated/learned/state-only ablations,
  comparable parameter budgets, 4,800 runtime-counted optimizer updates,
  autoregressive horizons 1/5/10, calibration, abstention, action intervention, and
  all prediction and realized-decision acceptance thresholds. Model selections must
  be content-addressed before the simulator outcome oracle can run.
- Gate 7 bound the executable trainer and explicitly verified that optimizer updates
  occur outside the first-loss condition that invalidated Round 665.
- Gate 8 executed and byte-identically replayed four models with exactly 1,200 runtime
  optimizer updates each (4,800 total). The bounded gate remained nontrivial with a
  final sampled mean of 0.786875. All final checkpoint hashes existed before the 48
  calibration targets opened; empirical calibration coverage was 0.9375. Prediction
  held-out, stress, model selections, and decision outcomes remain closed.
- Gate 9 bound the outcome-blind selection source and proved it imports no simulator,
  reads no reward or protected prediction target, and uses only model rollouts and the
  frozen decision cost.
- Gate 10 computed and byte-identically replayed one candidate choice for each of five
  selectors across all 64 scenes. All 320 choices are content-addressed by selection
  receipt `f56c6cc47deab603cf960c462a7f3ec3e8f003a2ff98bdc9aa2a417fc8669465`.
  Decision outcomes still do not exist.
- Gate 11 froze the one-time prediction/stress evaluator. Its first attempted execution
  stopped before target loading on a lineage-field mismatch; the source was corrected,
  re-hashed, and reauthorized while targets remained closed.
- Gate 12 opened prediction-held-out and stress once. The prediction branch passed 8
  of 12 conjunctive criteria. The gated hybrid fixed Round 666's principal failure:
  nominal one-step RMSE was 0.235827 versus 0.264741 for learned-only, and it also beat
  learned-only at horizon 10 and the analytical prior at all three horizons. It failed
  the frozen gated-versus-ungated margin, the deliberately shifted stress comparison,
  abstention retention, and abstention error separation. The prediction branch is
  therefore a preserved negative result. Decision outcomes still do not exist.

The pinned simulator decision oracle will still be executed against the selections
sealed at Gate 10. Its result cannot reverse the negative final verdict, but it is
required to determine whether improved nominal dynamics translated into better action
choice and to inform the next fresh campaign without selectively abandoning a
preregistered branch.

## Decision result and final seal

- Gate 13 authorized the pinned simulator outcome oracle only after all 320 model
  selections were sealed. No selector could observe its candidate outcomes.
- Gate 14 executed all 576 scene/candidate outcomes and reproduced them byte-for-byte
  in an independent full replay. The decision branch passed 3 of 5 conjunctive
  criteria. The gated selector improved mean realized goal distance over the analytic
  selector (`0.114710` versus `0.121303`) but not learned-only (`0.111258`). Random
  choice was best (`0.107754`). Every selector had zero success at the frozen four-
  centimetre threshold, proving that the ten-step candidate set was not a useful
  success-level decision benchmark.
- Gate 15 seals the complete experiment. Prediction is 8/12 and decision is 3/5;
  therefore the campaign verdict is
  `sealed_valid_negative_prediction_and_decision_experiment`. The gated model fixed
  Round 666's nominal learned-only comparison, but it did not prove a useful gate over
  the ungated hybrid, robust stress behavior, informative abstention, or superior
  realized decision quality.

The opened targets and outcomes cannot be used for a retry. The next campaign must
use fresh protected populations. Before protection, it must qualify candidate-horizon
feasibility exclusively on training-role scenes: nonzero oracle success, meaningful
outcome spread, and sufficient regret separation are prerequisites for freezing the
decision benchmark. No learned-model, hardware, safety, deployment, or physical-
execution authority is granted by this seal.
