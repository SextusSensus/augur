# Round 491 preregistration: matched physical-intervention effect audit

## Objective

Begin moving from predictive physical reasoning toward evidence-backed causal
reasoning. Audit paired real or simulator transition observations collected under a
declared candidate action and a declared reference action from matched initial-state
strata, without treating model-generated counterfactuals as causal evidence.

For outcome channel `k` and matched stratum `g`, estimate the finite-sample action
effect as

\[
\widehat{\tau}_{gk}=\overline{Y}_{gk}^{\mathrm{action}}
-\overline{Y}_{gk}^{\mathrm{reference}},
\]

using exact bounded fixed-point sums and explicitly declared assignment evidence.

## Preregistered gates

1. content-bind a transition-grounded proposal, candidate action descriptor, reference
   action descriptor, outcome-channel schema, and physical transition observations;
2. require action/reference observations to share embodiment, action space, horizon,
   channel schema, measurement units, and declared initial-state matching stratum;
3. distinguish randomized assignment, externally controlled assignment, and
   observational assignment; never silently promote observational pairs to causal;
4. require unique episode, source, partition, observation, initial-state, and action
   lineage, with no fitting/calibration reuse in the final intervention audit;
5. compute group counts, exact bounded fixed-point sums, means, and action-minus-
   reference effects using checked arithmetic and canonical rationals;
6. require declared minimum action and reference counts in every audited stratum and
   channel, returning an accepted insufficiency result rather than imputing data;
7. preserve per-stratum assignment mechanism, balance evidence, observation identities,
   exact effect estimates, and sign classifications;
8. certify a finite matched interventional effect only for randomized or externally
   controlled assignments with declared matching and complete evidence;
9. reject crossed actions, post-treatment matching variables, duplicate episodes,
   source/partition leakage, unit mismatch, nonexact encodings, overflow, hidden fields,
   altered summaries, reserved fields, and aliases atomically;
10. expose deterministic C17 ABI v155 while denying population causal transport,
    absence of unmeasured confounding outside randomized assignment, model truth,
    objective validity, safety, controller authority, hardware approval, and execution.

## Claim boundary

Passing will establish only a finite-sample, evidence-qualified action effect for the
audited matched strata and outcomes. It will not establish universal physical laws,
transport the effect to unseen robots or environments, validate the planning objective,
or authorize an action. Simulator interventions must remain labeled simulator evidence;
they are not automatically real-world causal evidence.
