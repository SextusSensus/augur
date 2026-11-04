# Round 80 Observable Episode-Physics Latent Plan

Date preregistered: 2026-08-09  
Status: **preregistered before latent computation or friction audit**

## Hypothesis

Prior observable transitions contain a compact signal about episode mechanics
that can be separated from current geometry and used for later system
identification without supplying simulator friction at inference.

## Frozen per-transition latent

From current velocity `v1`, prior velocity change `dv`, prior action `a`, prior
displacement `dx`, duration `dt`, contact `c`, and impulse `J`, recover
`v0 = v1 - dv` and emit eight dimensioned/normalized coordinates:

1. signed speed decay `(||v0||-||v1||)/dt` (`m/s^2`);
2. nonnegative dissipation `max(0, coordinate 1)` (`m/s^2`);
3. action tracking `dot(v1,a)/(||a||^2 + 0.01)` (dimensionless);
4. path efficiency `||dx||/(||a|| dt + 0.01)` (dimensionless);
5. velocity-change per impulse `||dv||/(J + 0.01)` (`1/kg`);
6. impulse per commanded speed `J/(||a|| + 0.05)` (`kg`);
7. lateral response `abs(v1_y)/(||v1|| + 0.01)` (dimensionless);
8. contact indicator (binary).

Uninitialized history refuses latent estimation. All constants and units are
frozen. Friction, context, role, depth, action name, goal, utility, oracle
future state, and simulator identity are forbidden inputs.

## Frozen episode aggregation

For each episode/context, aggregate every initialized transition with equal
weight using the coordinate-wise median and interquartile range, yielding 16
coordinates. The audit may group rows by episode only after per-row inference;
the deployed estimator itself receives no episode identity.

## Frozen identifiability audit

Friction is an audit label only. Fit a standardized ridge decoder from the 16
source episode fingerprints using leave-one-source-context-out selection over
ridge `{0.01, 0.1, 1, 10, 100}`. Select by worst absolute held error, then mean
error, then larger ridge. Refit on all five sources and evaluate the untouched
three interpolation contexts.

## Frozen gates

1. exact Round 67/75/79 lineage, equations, constants, ordering, units, and
   input schema;
2. exactly 3,136 initialized rows yield finite latents; all 56 roots refuse;
3. no forbidden field is read by per-transition estimation or aggregation;
4. deterministic 16-coordinate fingerprint for each of eight contexts with no
   missing/duplicate row contribution;
5. source leave-one-context worst absolute friction error <=0.30 and mean
   absolute error <=0.20;
6. unseen mean absolute friction error <=0.25 and maximum <=0.40;
7. predicted friction is monotonically ordered with true friction at Spearman
   rho >=0.80 over all eight contexts;
8. shuffling source friction labels with frozen seed 805 increases held mean
   error by at least 50%; removing action/contact/impulse coordinates increases
   held mean error by at least 20%;
9. fingerprint remains nonconstant after grouping by lateral offset and surface
   gap, and a geometry-only decoder performs at least 20% worse on held mean
   error than the full latent decoder;
10. root, malformed flag/vector, nonfinite quantity, negative impulse, metadata
    injection, changed schema/equation/unit, missing row, and duplicate row
    refuse; latents, decoder selection, predictions, ablations, and identities
    reproduce in-process and in a child process while upstream remains unchanged.

## Claim boundary

Passing accepts observable episode-physics latent identifiability on this small
simulated benchmark. It does not establish transition improvement, recursive
rollout, planning, policy, hardware, safety, or deployment. The decoder is an
audit instrument and simulator friction is not a runtime model input/output.

## Planned artifacts

- `src/episode_physics_latent.py`;
- `configs/round80_observable_episode_physics_latent.json`;
- `experiments/80_observable_episode_physics_latent_harness.py`;
- `data/round-80-observable-episode-physics-latent.json`;
- `docs/rounds/80_observable_episode_physics_latent.md`.
