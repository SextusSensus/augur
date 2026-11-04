# Round 40 Contact-Identification Intervention Substrate Plan

Date preregistered: 2026-08-09  
Status: **preregistered after target audit and before Round 40 implementation**

## Audit result motivating this round

The exact Round 34 dataset contains zero forecast contacts and zero forecast
impulse in fit, selection, calibration, and interpolation. Training a contact
classifier on it would be meaningless.

## Question

Can matched future-action interventions create a balanced, causal, physically
valid contact target suitable for subsequent model training?

## Protocol

Reuse the Round 34 settle, approach, pulse, and `1/60 s` diagnostic phases.
From the identical pre-forecast state for each paired seed and mechanism, run
one `0.1 s` forecast with each action:

- `retract`: `[-0.50, 0.0] m/s`;
- `idle`: `[0.0, 0.0] m/s`;
- `chase`: `[1.20, 0.0] m/s`;
- `fast_chase`: `[1.50, 0.0] m/s`;
- `lateral_chase`: `[1.20, ±0.45] m/s`, sign fixed by paired seed.

The future command is an allowed model input; future contact and impulse are
targets only. Source roles remain mechanism-balanced across friction
`[0.10,0.30,0.55,0.80,1.10]`. Interpolation uses `[0.20,0.65,0.95]`.

## Frozen gates

1. exact process-isolated PyBullet protocol, fixed time step, phase order,
   finite trace, energy below `20 J`, and workspace containment;
2. source roles have equal episode counts per friction and action, with unique
   simulator seeds and exact five-action matched groups;
3. contact prevalence in every source role and interpolation lies between 20%
   and 80%;
4. every role contains both contact and no-contact examples for at least three
   of the five friction levels;
5. within every paired group, fast chase contact rate is at least 60 percentage
   points above retract, and chase-family mean impulse exceeds retract by at
   least `0.01 N s`;
6. reported impulse is positive exactly when meaningful contact force occurs;
   no-contact impulse is zero within `1e-12 N s`;
7. pre-forecast state is byte-identical across the five interventions of every
   matched group, proving that only future action changes;
8. declared input contains pre-forecast state/context plus future command but no
   future contact, impulse, descriptor, friction label, or target leakage;
9. malformed actions, excessive speed, invalid duration, nonfinite commands,
   missing future command, target injection, and malformed simulator requests
   are refused;
10. dataset, matched effects, balance metrics, refusals, and evidence reproduce
    byte-identically in another process while Round 34 remains unchanged.

## Decision after the round

Only a passing substrate justifies learned contact occurrence and impulse-
uncertainty training. Passing does not itself validate a contact predictor.

## Planned artifacts

- `src/contact_substrate.py`;
- `configs/round40_contact_substrate.json`;
- `experiments/40_contact_substrate_harness.py`;
- `data/round-40-contact-substrate.json`;
- `docs/rounds/40_contact_identification_substrate.md`.
