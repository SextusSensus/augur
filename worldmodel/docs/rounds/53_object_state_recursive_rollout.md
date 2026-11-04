# Round 53: Object-State Recursive Rollout Diagnostic

Date: 2026-08-09  
Result: **not accepted (9/10 gates passed)**  
Evidence: `data/round-53-object-state-recursive-rollout.json`

## Result

The frozen Round 51 model recursively replaced object position and velocity over
five transitions in 40 held-out sequences. It made 160 recursive substitutions,
performed no fitting or parameter updates, and remained finite throughout.

The experiment does not establish autonomous rollout. Recorded recent-force and
recent-impulse history were retained as oracle endogenous inputs because the
current model has no impulse-magnitude head. The preregistered endogenous-closure
gate therefore failed and could not be waived by favorable errors.

## Horizon results

| Role | Horizon | Position model / persistence RMSE | Velocity model / persistence RMSE | Support coverage |
|---|---:|---:|---:|---:|
| Calibration | 1 | `0.00650 / 0.01777 m` | `0.11486 / 0.30753 m/s` | 100% |
| Calibration | 2 | `0.01571 / 0.05063 m` | `0.20699 / 0.42139 m/s` | 100% |
| Calibration | 3 | `0.02394 / 0.08047 m` | `0.23790 / 0.45294 m/s` | 100% |
| Calibration | 4 | `0.03243 / 0.10320 m` | `0.33043 / 0.49352 m/s` | 92% |
| Calibration | 5 | `0.04732 / 0.13400 m` | `0.30458 / 0.48442 m/s` | 84% |
| Unseen friction | 1 | `0.00752 / 0.01861 m` | `0.14773 / 0.32933 m/s` | 100% |
| Unseen friction | 2 | `0.01820 / 0.05398 m` | `0.20843 / 0.41966 m/s` | 100% |
| Unseen friction | 3 | `0.02874 / 0.08759 m` | `0.30230 / 0.49313 m/s` | 100% |
| Unseen friction | 4 | `0.03430 / 0.11254 m` | `0.32234 / 0.48525 m/s` | 80% |
| Unseen friction | 5 | `0.04814 / 0.14425 m` | `0.36702 / 0.57342 m/s` | 80% |

State prediction beat recursive constant-velocity persistence at every horizon
in both roles. All outputs remained inside the preregistered displacement and
speed envelopes. Nevertheless, error grew and support coverage declined at
later horizons.

## Contact warning

Aggregate recursive contact quality passed its role-level gate, but unseen
horizon 4 degraded to AUROC `0.8182`, Brier improvement `-38.57%`, and ECE
`0.3013`. This slice is evidence that recursively perturbed object state can
destabilize contact probability even while aggregate metrics look acceptable.

## Gate decision

Passed:

- exact frozen lineage and checkpoint identities;
- exact substitution and coverage;
- per-horizon state advantage;
- bounded final-horizon compounding;
- aggregate contact, support, and physical-envelope gates;
- strict oracle labelling and refusal behavior;
- byte-identical reproduction with unchanged upstream artifacts.

Failed:

- **full endogenous closure**: force and impulse history were observed rather
  than generated, and no accepted impulse output exists.

## Accepted boundary

Diagnostic evidence only: **bounded object-state recursion with oracle
endogenous force/impulse history**. No full recursive world-model, planning,
policy, hardware, or safety authority is accepted.

## Reproducibility

- core SHA-256:
  `53a4d5f467844f6f5e2a2c7d5c371c87e4c7b6d7034d9f63a0fe0ba18eb176ed`;
- evidence SHA-256:
  `e81e96da6899a3620d37a03b4c1ed33f0ece0c7246d7c4f3ba859c3de1954583`.

## Next falsifiable step

Build and validate a conditional impulse-magnitude distribution linked to the
accepted contact-occurrence head. Then generate both force and impulse history
inside the rollout, re-audit the horizon-4 contact failure, and require full
endogenous closure before claiming recursive authority.
