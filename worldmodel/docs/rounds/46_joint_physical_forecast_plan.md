# Round 46 Joint Physical Forecast Plan

Date preregistered: 2026-08-09  
Status: **preregistered before joint-result inspection**

## Question

Can frozen learned position, action-conditioned hybrid velocity, and calibrated
force-contact occurrence simultaneously retain authority on identical episodes
and be consumed through one fail-closed forecast contract?

## Frozen components

- Round 39 learned position checkpoint;
- Round 45 action-conditioned velocity checkpoint and authority;
- Round 43 occurrence checkpoint and authority;
- exact Round 40 episodes and Round 41 force-bearing target.

No component may be refit. Round 40 calibration grants shared-task position
authority only if the frozen position model improves at least 20% over
persistence. Existing velocity and occurrence authorities remain separately
identity-bound.

## Joint contract

The contract contains exactly `position`, `velocity`, and
`force_contact_probability`. Each quantity carries its own component and
authority SHA-256 identity, validity flag, and provenance. The envelope also
binds the Round 40 dataset and `0.1 s` horizon. Consumers must name required
quantities and receive nothing if any requested quantity is invalid or any
identity differs. No impulse field exists.

## Frozen gates

1. exact Round 39, 40, 41, 43, 44, and 45 lineage and checkpoint identities;
2. all three frozen predictions/metrics reproduce their authoritative prior;
3. source calibration grants position authority and retains existing velocity
   and occurrence authority;
4. calibration joint-valid coverage >= 95% and all three quality gates pass;
5. unseen-friction joint-valid coverage >= 80%, position improves >= 20%,
   velocity improves >= 10% over its best baseline, and contact retains AUROC
   >= 0.90, Brier improvement >= 20%, ECE <= 0.15;
6. each action has finite joint outputs and the chase-family velocity model
   beats persistence;
7. an identity-matched consumer accepts all three quantities together and
   valid declared subsets independently;
8. invalid/partial quantities, changed component/authority/dataset identities,
   duplicate/unknown requirements, malformed schema, horizon mismatch, target/
   friction/future injection, and impulse fields are refused;
9. zero refitting and zero inference target, descriptor, friction, or future-
   telemetry reads; future command is explicitly consumed;
10. forecasts, metrics, refusals, and core evidence reproduce byte-identically
    in another process while prior artifacts remain unchanged.

## Claim boundary

Passing accepts one short-horizon joint position-velocity-contact forecast on a
simulated action-conditioned friction task. It does not authorize impulse,
multi-step rollout, planning, control, hardware, or safety.

## Planned artifacts

- `src/joint_physical_forecast.py`;
- `configs/round46_joint_physical_forecast.json`;
- `experiments/46_joint_physical_forecast_harness.py`;
- `data/round-46-joint-physical-forecast.json`;
- `docs/rounds/46_joint_physical_forecast.md`.
