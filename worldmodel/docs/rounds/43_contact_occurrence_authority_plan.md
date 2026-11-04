# Round 43 Contact-Occurrence Authority Plan

Date preregistered: 2026-08-09  
Status: **preregistered before implementation-result inspection**

## Question

Can the frozen Round 42 occurrence component independently earn a fail-closed,
identity-bound probability contract without inheriting authority for impulse?

## Frozen inputs and data roles

Use the exact Round 40 trajectories, Round 41 force-bearing target, Round 42
calibration/authority split, and the occurrence submodel already stored in the
Round 42 checkpoint. No weights, temperature, thresholds, features, or splits
may be refit. Source authority and unseen-friction interpolation are audits only.

## Contract

The sole scientific output is `force_contact_probability` in `[0, 1]`. It is
valid only when an occurrence-authority artifact authorizes the frozen model and
the caller supplies the exact model, authority, target, and dataset identities.
There is no impulse field. Consumers must explicitly require validity before
using the probability.

## Frozen gates

1. exact Round 40-42 dataset, target, split, evidence, and occurrence identity;
2. the checkpoint occurrence payload and all predictions are unchanged from
   Round 42;
3. no model fitting, temperature selection, target read, friction read,
   descriptor read, or future-result read occurs at inference;
4. source authority AUROC >= 0.90, Brier improvement >= 30%, ECE <= 0.15;
5. interpolation AUROC >= 0.90, Brier improvement >= 20%, ECE <= 0.15;
6. every emitted probability is finite, bounded, valid, and model-sourced;
7. the consumer accepts an identity-matched valid occurrence prediction;
8. malformed authority, invalid probability/validity, missing input, injected
   target/friction/future result, changed identities, and impulse fields fail;
9. the Round 42 impulse claim remains explicitly invalid and absent;
10. core evidence reproduces byte-identically in another process while all
    prior evidence and the frozen checkpoint remain unchanged.

## Claim boundary

Passing accepts only calibrated force-bearing contact-occurrence probability on
the Round 40 short-horizon simulation task, including its tested friction
interpolation. It does not authorize impulse, general collision prediction,
state integration, action choice, hardware control, or safety.

## Planned artifacts

- `src/contact_occurrence_contract.py`;
- `configs/round43_contact_occurrence_authority.json`;
- `experiments/43_contact_occurrence_authority_harness.py`;
- `data/round-43-contact-occurrence-authority.json`;
- `docs/rounds/43_contact_occurrence_authority.md`.
