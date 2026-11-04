# Round 63 Richer Physical Decision Substrate Plan

Date preregistered: 2026-08-09  
Status: **preregistered before new simulator outcomes are generated**

## Question

Can a matched, one-step PyBullet substrate with varied approach geometry and
command intensity expose at least three genuinely oracle-optimal physical
strategies under the unchanged Round 62 objective suite?

## Frozen physical design

Eight contexts are split before simulation: five calibration frictions
`[0.10, 0.30, 0.55, 0.80, 1.10]` and three interpolation frictions
`[0.20, 0.65, 0.95]`. Contexts alternate initial surface gap `0.01/0.03 m` and
lateral offset `0/+0.018/-0.018 m`. Object mass is `0.22 kg`, side length
`0.08 m`, pusher radius `0.035 m`, and each intervention lasts `0.20 s` at
PyBullet's fixed `1/240 s` step.

Each context is reset to an identical state for these seven interventions:

| Action | Velocity command (`m/s`) | Intended mechanism |
|---|---:|---|
| retract | `[-0.40, 0.00]` | move away |
| idle | `[0.00, 0.00]` | hold |
| cautious_push | `[0.35, 0.00]` | low-effort contact |
| steady_push | `[0.75, 0.00]` | controlled progress |
| fast_push | `[1.35, 0.00]` | high-progress impact |
| left_arc | `[0.85, 0.45]` | oblique left approach |
| right_arc | `[0.85, -0.45]` | oblique right approach |

The action names do not establish distinct strategies; only distinct measured
outcomes and oracle optima can do that.

## Frozen objective audit

Reuse the exact Round 62 suite artifact and all six regimes without changing a
scale, weight, equation, direction, tie rule, or identity. Compute utility from
simulator object x displacement, force-bearing contact, normal impulse, and the
declared action vector. No world-model prediction is read.

## Frozen gates

1. exact Round 62 suite identity and byte hash; exact simulator protocol,
   physical parameters, contexts, units, action vectors, and duration;
2. exactly 56 matched trials and 48 decisions with seven candidates each,
   zero model-prediction reads, and identical reset state within each context;
3. at least three distinct oracle-optimal actions overall, in calibration, and
   in interpolation contexts;
4. no action exceeds 70% of selections overall or within either role;
5. every context changes oracle choice across at least two regimes;
6. at least three intervention outcome signatures exist per context, where a
   signature is `(contact, dx rounded to 1e-6 m, impulse rounded to 1e-6 N*s)`;
7. at least 75% of decisions have a unique optimum with margin >=0.02 and all
   utilities and physics telemetry are finite;
8. at least one non-idle low/medium-speed action and one high/oblique action are
   oracle-optimal, preventing a renamed idle-versus-fast result;
9. malformed contexts/actions, excessive speed, negative gap/duration/outcome,
   changed suite identity, and target/model-field injection are refused;
10. dataset, decisions, metrics, refusals, and identities reproduce in a child
    process while Round 62 and simulator source remain unchanged.

## Claim boundary

Passing accepts only a decision-diverse, simulator-oracle benchmark suitable
for the next goal-conditioned model audit. It does not validate model action
selection, planning, policy learning, safety, hardware, or deployment.

## Planned artifacts

- `src/physical_decision_substrate.py`;
- `configs/round63_richer_physical_decision_substrate.json`;
- `experiments/63_richer_physical_decision_substrate_harness.py`;
- `data/round-63-richer-physical-decision-substrate.json`;
- `docs/rounds/63_richer_physical_decision_substrate.md`.
