# Round 26 Latent Physical-Mechanism Reasoning Plan

Date preregistered: 2026-08-09  
Status: **preregistered before simulator modification, trajectory generation, or
Round 26 result inspection**

## Scientific Question

Can a structured world model use a short observed interaction history to infer
changed physical dynamics and improve an eight-step object-state forecast under
held-out mass, friction, control-latency, and contact-geometry regimes?

Round 25 showed that generic input extremity is not equivalent to physical
difficulty. Round 26 changes actual simulator mechanisms and retains genuine
future targets. It also makes the observability boundary explicit: a hidden
mechanism cannot be detected from the future command sequence alone, so a
context-conditioned model receives only past commanded actions and observed
state responses.

## Simulator and Representation

Extend the existing process-isolated `simulators/pybullet_planar_bridge.py`
protocol without breaking its current callers. New validated initialization
fields are:

- object mass in kilograms;
- lateral friction coefficient;
- linear damping;
- robot and object collision radii in metres;
- integer command-latency substeps; and
- actuator gain.

Omitted fields retain the exact Round 13/14 defaults. PyBullet produces every
state target. No project transition equation may manufacture a target.

The structured state is:

- two-dimensional robot position;
- sixteen-dimensional ordered object-boundary keypoints derived exactly from
  the simulated object pose and declared collision radius; and
- two-dimensional commanded next robot position for each step.

The keypoints are a state representation, not visual input or 3D generation.

## Episode Protocol

Each deterministic episode contains:

1. a four-step probe/context prefix containing non-contact approach and contact
   excitation; and
2. an eight-step forecast suffix with a frozen future command sequence.

The model receives the four past robot/object states and commands, the state at
forecast start, and the eight proposed future commands. Future observed states
are scoring targets only.

Every episode is regenerated in a matched family: identical initial state and
command sequence under nominal and shifted mechanisms. This supports direct
paired mechanism-effect measurement without claiming real-world causality.

## Regimes and Data Boundary

The nominal/default mechanism is PyBullet mass `0.22 kg`, friction `0.55`,
linear damping `0.72`, radii `0.04 m`, zero latency, and actuator gain `1.0`.

Source training regimes vary one mechanism inside declared interior ranges:

- mass: `0.14`, `0.22`, `0.30 kg`;
- friction: `0.35`, `0.55`, `0.75`;
- latency: `0`, `1` controller substep;
- object radius: `0.035`, `0.040`, `0.045 m`; and
- actuator gain: `0.85`, `1.0`, `1.15`.

Held-out mechanism tests use values outside those source interiors:

- heavy mass: `0.44 kg`;
- low friction: `0.15`;
- latency: `3` controller substeps;
- large object radius: `0.055 m`;
- low actuator gain: `0.70`; and
- a composite regime combining all five held-out values.

Deterministic episode identifiers create disjoint source fit, model selection,
risk-reference, calibration, nominal test, and six shifted test sets. No shifted
episode or shifted descriptor may enter fitting, selection, normalization, risk
reference, or calibration.

Before model scoring, an independent paired-effect audit must report each
shift's endpoint displacement from its matched nominal episode. A regime that
does not measurably change any target remains reported and causes the mechanism-
validity gate to fail; it may not be silently removed.

## Models and Comparators

All predictors share the Round 24 direct horizon-8 residual-ridge family and
frozen selection procedure.

1. **context-conditioned model:** adds response features computed only from the
   four observed prefix transitions, including commanded versus realized robot
   displacement, contact onset, object/robot displacement ratio, response lag,
   and residual motion;
2. **context-ablated model:** receives the forecast initial state and future
   commands only;
3. **oracle-descriptor comparator:** receives the true simulator mechanism
   parameters and provides an explicitly privileged upper reference; and
4. **persistence:** holds the object state fixed.

The context-conditioned model may infer effects but may not read the simulator
parameters. Source descriptors are available only to the oracle comparator.

For uncertainty, apply the frozen Round 25 local-16 residual-scale method to
context features using only source risk-reference episodes. Round 24 leverage
is the matched baseline. Both are calibrated on source-only episodes at nominal
90% marginal coordinate coverage. No method is reselected on shifts.

## Metrics

For nominal and each held-out regime report:

- all-coordinate and dynamic endpoint RMSE in metres;
- paired mechanism effect relative to nominal;
- context versus ablated improvement and oracle-gap closure;
- marginal and complete-endpoint coverage;
- Spearman uncertainty/error association and worst-error-quintile AUROC;
- retained-lowest-50% versus overall RMSE; and
- episode/window counts and contact/probe diagnostics.

## Frozen Acceptance Gates

Round 26 passes only if all gates pass:

1. the extended bridge preserves byte-equivalent default initialization and
   Round 13/14 behavior while rejecting invalid mechanism fields;
2. every target is returned by the independent PyBullet process, all episode
   sets are disjoint, and no future observation or held-out descriptor enters a
   model input;
3. all six shifted regimes produce finite deterministic trajectories, and at
   least four individual regimes plus the composite have nonzero paired object
   endpoint effects above `1e-5 m` in at least half their episodes;
4. on the combined six-regime shifted test, the context-conditioned model has
   at least 10% lower dynamic endpoint RMSE than context ablation and remains
   better than persistence;
5. context conditioning improves dynamic RMSE over ablation in at least four of
   five individual mechanism shifts and the composite regime;
6. on combined shifted data, context closes at least 35% of the RMSE gap between
   context ablation and the privileged oracle comparator;
7. source calibration marginal coverage is 89%-100%, and shifted coverage for
   both local-16 and leverage is fully reported without a required nominal
   guarantee under shift;
8. on combined shifted data, frozen local-16 uncertainty has Spearman at least
   0.20, worst-quintile AUROC at least 0.65, and exceeds leverage on both;
9. future-state injection, oracle-descriptor injection into context inference,
   shifted-regime fitting/calibration, split overlap, invalid mass/friction/
   damping/radius/latency/gain, missing context, non-finite state, and malformed
   simulator responses are refused;
10. datasets, models, paired effects, metrics, refusals, and artifacts reproduce
    byte-identically in a separate process while Rounds 13, 14, and 25 remain
    unchanged.

The gates intentionally allow a negative result. In particular, quasi-static
contact may make mass or friction unobservable; that is a simulator/mechanism
finding and must not be hidden by changing regimes after inspection.

## Claim Boundary

Passing supports structured context adaptation to controlled mechanism changes
in one process-isolated PyBullet planar benchmark. It does not establish general
system identification, causal discovery, contact-force prediction, 3D
reasoning, sim-to-real transfer, real robot reliability, or safety approval.

## Planned Artifacts

- backward-compatible extension of `simulators/pybullet_planar_bridge.py`;
- `src/mechanism_reasoning.py`;
- `configs/round26_latent_mechanism_reasoning.json`;
- `experiments/26_latent_mechanism_reasoning_harness.py`;
- `checkpoints/round-26-mechanism-reasoning-v0_1.json`;
- `data/round-26-latent-mechanism-reasoning.json`; and
- `docs/rounds/26_latent_mechanism_reasoning.md`.
