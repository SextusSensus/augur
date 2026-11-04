# Round 638 Counterfactual and Long-Horizon Benchmark Progress

Status: sealed; 10/10 gates pass; no score awarded  
Overall completion: 94.40% (94% shorthand)  
Actual training: 2%  
Repository hardware dispatch: false  
Physical execution authority: false

## Gate 1 — causal episode manifest — passed

- Four complete paired-intervention causal groups cover arm/mobile embodiments and
  contact, free-motion, and obstacle regimes. Each pair binds one shared pre-action
  history and two distinct action sequences.
- Calibration and test each contain two whole causal groups with no group overlap.
  Horizons 1, 4, and 8 are mandatory for every case, producing 24 hidden target
  commitments and zero disclosed target bytes.
- Omission, duplication, cross-group pairing, shared-history mismatch, action reuse,
  horizon/target omission, lifecycle overlap, predecessor substitution, authority,
  package-tamper, and relocation checks pass 16/16. Manifest identity:
  `167e6900f9b2db535d4ea2aa1935132fc8ee03f6297493ce9f813b82ce40f5ed`.
  Evidence identity:
  `bce0dcdff007b9d312f8f532be5d875d69164a1eb71901a9966d52b0c714167a`.

Gate 1 proves benchmark topology and target hiding only. It is not actual external
evaluation, trained-model quality, hardware evidence, or authority.

## Gate 2 — blind trajectory commitment — passed

- A development Ed25519 signature binds one prediction for every Gate 1 case and
  horizons 1, 4, and 8: 24 recurrent trajectory points in total.
- Every point includes a finite six-component physical state, contact and constraint
  probabilities, epistemic radius, and aleatoric scale. Each case binds its exact
  action-sequence receipt and benchmark-manifest identity.
- Case omission/duplication, action substitution, missing/reordered horizons,
  nonfinite state, invalid probability/uncertainty domains, target access, prediction
  replacement, benchmark substitution, package/signature/manifest tampering, and
  relocation attacks fail closed. Sixteen checks pass. Commitment:
  `cf6d93b5770aef83c9bbb879c11cb7158c196ee38593fa1b5e995683f7aafa3a`.
  Evidence identity:
  `80103779700526df2ae8d3088727e59549379176eea642d84858ef0f57781dcb`.

## Gate 3 — controlled trajectory opening — passed

- The evaluator opens all 24 target trajectory points only after the signed Gate 2
  commitment. Each opened canonical target byte sequence matches its Gate 1 SHA-256
  commitment.
- The opening binds the exact benchmark and prediction identities, is signed by a
  development evaluator key, and leaves the prediction package byte-identical.
- Early opening, lineage substitution, authority escalation, case/horizon omission,
  target mutation, opening/signature/manifest/target tampering, and relocation attacks
  fail closed. Sixteen checks pass. Opening receipt:
  `45c5779a9ce05de991c36d6254295eb69efcd6c6dcedb2280effe78c5d52a0f4`.
  Evidence identity:
  `73dc497bbc99f5ff62571d59dfeac292119b38011364d6a36f6e3b312e46d821`.

Gates 1–3 pass 48/48 checks. The targets and predictions are development fixtures,
not a trained checkpoint or actual external evaluation.

## Gate 4 — counterfactual effect metrics — passed

- For every causal pair and horizon, the evaluator computes the signed kinematic
  effects `prediction(a) - prediction(a')` and `target(a) - target(a')` in frozen
  manifest order. Four pairs times three horizons produce twelve effect rows.
- The fixture yields weighted effect RMSE `0.011426091000668418`, mean direction
  agreement `0.9982427479816298`, contact-effect MSE `0.02994166666666667`, and
  constraint-effect MSE `0.019000000000000006`. Event effects remain separate from
  continuous state effects.
- Lineage, orientation, weight, horizon, epsilon, threshold, post-hoc update,
  prediction/target, report/signature/manifest, determinism, and relocation attacks
  fail closed. Sixteen checks pass. Report:
  `b8139a41ed3f716ea99dec5d08e6d65ca35fd31666a4c4dcf6d29af4d6905029`.
  Evidence identity:
  `65d0797d8438de9e4a0ebca1237059fa8a88f5f9d510c34378b2335f3a9a4a7b`.

Gates 1–4 pass 64/64 checks. Counterfactual metric-family implementation is now
available, but the measured values are fixture results rather than external evidence.

## Gate 5 — long-horizon metrics — passed with fixture drift failure preserved

- The evaluator independently recomputes weighted state RMSE, contact Brier,
  constraint Brier, and observed constraint-violation rate for all eight cases at
  horizons 1, 4, and 8: 24 case-horizon rows.
- State RMSE is `0.002041241452319314`, `0.007216878364870328`, and
  `0.010704360482220949` at horizons 1, 4, and 8. Discounted state RMSE is
  `0.006010465103621715` and passes its threshold.
- H8/H1 drift amplification is `5.244044240850764`, exceeding the frozen maximum
  `4.0`. Therefore `all_required_horizons_passed` is false; the passing aggregate
  cannot hide the failed drift condition.
- Lineage, horizon, weight, discount, drift-floor, per-horizon threshold, post-hoc
  update, prediction/target, report/signature/manifest, determinism, and relocation
  attacks fail closed. Sixteen implementation checks pass. Report:
  `6da87078f74e4980bdbcfdba3ea9d5c79157950426d39da0a58170942f6faf1d`.
  Evidence identity:
  `682445ca77c059941c9fa0d28afede0f6c5c4ce6b6d63bfd51fb327ac5e90234`.

Gates 1–5 pass 80/80 implementation checks. Both missing metric-family mechanisms now
exist, but this fixture retains a real long-horizon drift failure and is not qualified.

## Gate 6 — uncertainty calibration — passed with fixture failures preserved

- All 24 case-horizon predictions are evaluated using total radius `epistemic_radius +
  aleatoric_scale`. Coverage, absolute coverage gap, and mean-radius sharpness are
  reported for all nine horizon × contact/free-motion/obstacle strata.
- Coverage and reliability pass in every stratum. H8 obstacle mean radius is `0.210`,
  exceeding the frozen sharpness maximum `0.200`.
- Horizon-selective risk passes at H4 and H8. At H1, the high-uncertainty half has zero
  mean realized error while the low-uncertainty half has `0.0014433756729740636`; the
  finite floor exposes a risk ratio `1443375672.9740636`, so H1 fails rather than
  producing non-JSON infinity or being silently accepted.
- Radius-rule, coverage, regime/horizon, threshold, calibration-update, post-hoc,
  lineage, prediction/target, report/signature/manifest, determinism, and relocation
  attacks fail closed. Sixteen implementation checks pass. Report:
  `f75d19c1fa025404eb8c5f1566e332ffb7fd7d2fff730f5555ee99be1ae29a1c`.
  Evidence identity:
  `f67ca30445946f9850b609b3a174f163a0cb3a125b4d4d233178ad34fac382fb`.

Gates 1–6 pass 96/96 implementation checks. The fixture remains unqualified because
of preserved drift, sharpness, and selective-risk failures.

## Gate 7 — physics consistency — passed for explicit fixture context

- A SHA-256-bound context declares SI units, horizon times, arm/mobile mass and scalar
  inertia, state limits, and per-case interval action-work budgets. It explicitly
  states that it is not calibrated hardware evidence.
- Sixteen trajectory intervals are checked with trapezoidal velocity integration and
  kinetic-energy balance; all 24 points are checked for contact/constraint state-event
  agreement and declared state limits.
- Maximum position and orientation integration residuals are both `0.06`; maximum
  positive energy-balance excess is `0.0`. Contact-state, constraint-state, and limit
  violation rates are all `0.0`, so the fixture-context thresholds pass.
- Unit, mass, work coverage/domain, context receipt, integration rule, threshold,
  context-update, post-hoc context/policy, prediction, report/signature/manifest,
  determinism, and relocation attacks fail closed. Sixteen checks pass. Report:
  `e1123e292f2254dc26b78af252a8fd0e01778739d9563a02001b1c98e80f3611`.
  Evidence identity:
  `fb3fa7b27e18044854b8688d9a3f1f41930b0dcf88834a3ce2bfff5a7d0f94a6`.

Gates 1–7 pass 112/112 implementation checks. Physics consistency passes only under
the declared fixture context; it is not robot calibration or physical validation.

## Gate 8 — lifecycle and subgroup verdict — passed

- The evaluator binds the exact seven preceding evidence identities. Calibration and
  test each contain two whole causal groups, share no causal group, and record zero
  post-test threshold or model updates.
- Required roles, arm/mobile embodiments, contact/free-motion/obstacle regimes, and
  horizons 1/4/8 are all present. Passing counterfactual and fixture-physics results
  remain separate from failed long-horizon and uncertainty requirements.
- The verdict is `request_model_revision`, scope `not-qualified`. It preserves exactly
  three measured failures: `long_horizon_drift`,
  `h8_obstacle_uncertainty_sharpness`, and `h1_uncertainty_selective_risk`. The six
  open requirements also include a trained external checkpoint, actual external
  evaluation, and calibrated physics context.
- Evidence substitution, subgroup/failure omission, self-promotion, evidence/upstream
  report tampering, verdict/signature/manifest tampering, determinism, and relocation
  checks pass 16/16. Verdict identity:
  `49cf364da4a581a22ad7842b8679b45b80422014d75708a4323564d93c8a1531`.
  Evidence identity:
  `8125e2aad3d702064009e200cbdcc0d5322883ff678f225ba9e333f2bef5f8bb`.

Gates 1–8 pass 128/128 implementation checks. Complete subgroup coverage does not
override failed measurements or convert fixture evidence into qualification.

## Gate 9 — no-code benchmark workflow — passed

- One JSON binds ten input fixtures/policies, eight exact upstream evidence identities,
  and nine ordered operations from causal-manifest construction through final gap
  reporting.
- The compiler embeds all ten inputs, eight stage packages, and eight evidence records
  into a self-contained offline bundle. It reproduces `request_model_revision` and the
  exact six open requirements without source or mathematical edits.
- Input/path traversal, operation omission/reordering, evidence substitution,
  training/network/deployment escalation, embedded input/stage/evidence/gap tampering,
  outer summary/manifest tampering, determinism, and deep relocation checks pass
  16/16. Workflow bundle:
  `9d66f8344899ca2317e7a17f7aa5b13da3225d08c83416bce961ed3565592d89`.
  Gap report:
  `8877d5c9e7571446b43621553f87f3fe61574959745f53f59317321f33c65515`.
  Evidence identity:
  `345fc156db8d121091e0521fc385a581f221b0aafb315afac6b1c1cd6656dd1b`.

Gates 1–9 pass 144/144 implementation checks. No fixture result is promoted to trained
or external evidence.

## Gate 10 — packaging and regression seal — passed

- All 144 focused checks replay from the frozen packages. Eleven installed Python
  files and nine installed CLIs match their source counterparts and installed CLI
  behavior is verified.
- The fresh strict native build and install pass. The complete registered regression
  passes 411/411 tests with zero failures in 905 seconds.
- The seal binds all nine upstream evidence files and exact Round 637 predecessor
  identity. Evidence identity:
  `7ab0d2a524a6a546cfabc5811949dfba2c3ee63bc4cf949fb8202e9a07c68317`.

Round 638 seals at 10/10 gates. Its benchmark machinery is complete, but the fixture
verdict remains `request_model_revision`; actual training, external evaluation,
calibrated hardware physics, and the three measured model-quality failures remain.
