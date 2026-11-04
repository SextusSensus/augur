# Round 48 Temporal Support Dispatch Plan

Date preregistered: 2026-08-09  
Status: **preregistered before support-result inspection**

## Question

Can a source-only support artifact prevent the unsupported later transitions
found in Round 47 from reaching a joint-forecast consumer while preserving the
validated first transition?

## Support artifact

Fit axis-aligned observable ranges from exact Round 40 source-fit contact inputs,
augmented with the physical velocity-reference interval. Expand non-invariant
ranges by 5%. Preserve invariant quantities exactly within `1e-12`, including
the `1/60 s` diagnostic reference and `0.1 s` forecast horizon. No target,
friction, future result, rollout error, or Round 47 label may determine support.

The guarded dispatcher checks support before consumption. Supported predictions
retain the Round 46 values and identities. Unsupported transitions emit current-
state placeholders, mark all three quantities invalid with `support_rejection`,
and cannot be consumed through the joint contract.

## Frozen gates

1. exact Round 40, 46, and 47 lineage and component identities;
2. support features/ranges use source fit only and no result labels;
3. at least 95% of new source and 95% of unseen step-0 transitions are supported;
4. no more than 5% of step-1-and-later transitions are supported;
5. every raw catastrophic transition is rejected in source and unseen roles;
6. supported transitions retain position/velocity noninferiority and contact
   Brier score <= 0.05 in both roles;
7. every unsupported transition uses exact declared placeholders and is refused
   by required-quantity consumption; supported transitions are accepted;
8. malformed support, invariant/reference changes, nonfinite inputs, target/
   friction/future injection, changed support/component identities, and attempts
   to mark rejected quantities valid are refused;
9. the dispatcher exposes no impulse field and performs zero model-result or
   target reads for its support decision;
10. support, decisions, refusals, and core evidence reproduce byte-identically
    in another process while Round 40-47 evidence remains unchanged.

## Claim boundary

Passing accepts fail-closed containment of the known temporal distribution shift.
It does not make later steps accurate or grant rollout authority. Unsupported
coverage is a prompt to collect data and improve state, not proof of safety.

## Planned artifacts

- `src/temporal_support.py`;
- `configs/round48_temporal_support_dispatch.json`;
- `experiments/48_temporal_support_dispatch_harness.py`;
- `data/round-48-temporal-support-dispatch.json`;
- `docs/rounds/48_temporal_support_dispatch.md`.
