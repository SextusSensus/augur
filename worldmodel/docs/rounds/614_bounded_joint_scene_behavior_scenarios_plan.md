# Round 614 plan: bounded joint-scene behavior scenarios

Status: active; preregistered before implementation  
Target ABI: v259

## Objective

Compose per-track ABI v258 physical behavior modes into simultaneous scene futures,
then evaluate robot action schedules against every retained joint future. This closes
the semantic gap between “each object might do several things” and “these objects do
particular things at the same time.”

## Preregistered construction

For a single identity history with tracked entities \(e_1,\ldots,e_n\), let
\(M_i\) be the complete ABI v258 mode set for entity \(e_i\). The unweighted joint
scenario set is the Cartesian product

\[
\mathcal S=M_1\times\cdots\times M_n.
\]

Every scenario retains one mode and conservative obstacle tube per entity, the
identity-history lineage, a canonical order-independent scenario identity, and no
probability. Identity alternatives remain separate parent scenario families. If the
complete plausible product exceeds declared capacity, ABI v259 fails closed; it may
not silently sample or prune modes without additional evidence.

## Gates

1. One two-object/four-mode fixture yields exactly 16 simultaneous scenarios with
   complete unique Cartesian coverage; a one-mode object reduces exactly.
2. Every scenario contains one and only one mode per distinct entity and retains the
   same parent identity history, world frame, epoch, horizon, and evidence lineage.
3. Canonical scenario content is invariant to input mode order and entity order.
4. Each scenario's complete obstacle set feeds ABI v249 and ABI v250; final action is
   the conservative aggregate over every scenario, with disagreement producing
   wait/replan rather than unsupported scenario selection.
5. Larger uncertainty or adding a plausible mode cannot strengthen the aggregate
   action claim.
6. Cross-history mixing, duplicate or missing modes, inconsistent horizons/frames,
   stale lineage, incomplete Cartesian coverage, product overflow, certificate
   tampering, NaNs, and aliases fail atomically.
7. Strict build, installed exported-symbol C consumer, metadata, header parity,
   predecessor chain, and full regression suite pass.

## Claim boundary

This round will establish finite simultaneous physical alternatives. It will not
establish learned joint behavior, interaction intent, calibrated scenario
probability, game-theoretic response, crowd prediction, raw perception, safety,
real-time guarantees, hardware validation, controller authority, or execution.
