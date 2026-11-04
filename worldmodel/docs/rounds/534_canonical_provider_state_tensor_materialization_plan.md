# Round 534 preregistration: canonical provider-state tensor materialization

## Objective

Connect the typed ABI v196 environment state to the ABI v187-v195 portable model
provider boundary. Materialize a dense provider input only through an explicit,
content-bound feature schema; never infer tensor position from incidental snapshot
order and never require image, video, or 3D generation.

## Mathematical contract

For feature slot \(i\), the schema selects one typed state channel \(k_i\), one
interval statistic \(s_i\in\{n,\ell,u,w\}\), an offset \(b_i\), and a nonzero scale
\(a_i\). The provider value is

\[
x_i=a_i(s_i-b_i), \qquad w=u-\ell.
\]

All source and transformed values must be finite. Channel identity includes entity
kind, entity ID, quantity, component, and unit. Schema slots are unique and ordered
by explicit tensor index. Lower and upper bounds remain available as independently
selectable features; uncertainty is never silently discarded by the mapper.

## Preregistered gates

1. define a fixed-capacity C17-compatible ABI v197 contract;
2. consume only structurally valid ABI v196 certificates with exact content identity;
3. require an explicit schema identity, state dimension, memory dimension, numerical
   mode, tensor layout, and one unique mapping per state slot;
4. support nominal, lower, upper, and interval-width statistics;
5. apply declared finite affine normalization and reject zero scale or overflow;
6. reject duplicate tensor slots, duplicate selected features, unknown channels,
   dimensional mismatch, capacity overflow, and nonzero unused fields;
7. abstain explicitly when an otherwise valid ingress is incomplete or a required
   schema channel is unavailable;
8. emit the exact `wm_offline_inference_provider_input` consumed by portable providers;
9. bind output provenance to the complete ingress and schema contents;
10. prove identical robot and virtual schema mechanics and permutation-independent
    materialization;
11. preserve unchanged outputs on invalid input and reject aliases;
12. keep perception correctness, dynamics truth, causality, controller authority,
    hardware approval, safety, deployment, and execution explicitly false;
13. pass strict consumers and focused integration on Windows and Linux, then rerun
    both complete suites and installed-header verification.

## Claim boundary

Passing will prove deterministic typed state-to-tensor materialization for tested
schemas. It will not prove that a chosen feature set is sufficient, that normalization
is statistically appropriate, that a provider is trained or correct, or that its
output is safe to execute.
