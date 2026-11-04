# Round 606 plan: observation-driven schedule revalidation

Status: preregistered before implementation

## Objective

Revalidate an ABI v250 execute/wait/replan proposal when a newer structured
environment observation and prediction epoch arrives before execution. Recompute the
complete schedule decision against the new evidence and emit `UNCHANGED`, `REVISED`,
or `CANCEL_REPLAN`, while keeping command execution outside the model.

## Mathematical contract

Let proposal $\pi_e$ be certified under evidence epoch $e$, and let $e'>e$ provide a
new time-aligned obstacle state and uncertainty lineage. Recompute

$$
\pi_{e'}=\arg\min_{\pi\in\mathcal A(e')}J(\pi;e')
$$

using the same declared objective and complete physics chain. `UNCHANGED` requires
the same semantic candidate, delay, and decision under fresh evidence. A different
admissible optimum is `REVISED`; no admissible schedule is `CANCEL_REPLAN`.

## Acceptance gates

1. ABI v251 C17 layout, strict build, install, metadata, and header parity.
2. Recompute and identity-bind the prior v250 request/certificate and the complete new
   v249 evidence chain; caller verdicts are never trusted.
3. A consistent new observation preserves an execute-now or wait proposal.
4. A newly observed crossing revises execute-now to wait or cancel/replan.
5. A previously blocked scene that clears revises replan to an admissible schedule.
6. Stale, replayed, nonmonotone, future-dated, or lineage-inconsistent epochs refuse
   atomically; unresolved evidence cannot yield unchanged authorization.
7. Time alignment explicitly propagates the new observation to the schedule origin;
   uncertainty never shrinks without declared new evidence.
8. Entity/schedule permutation, time-origin translation, path refinement, and common
   rigid-frame transforms preserve the semantic revision.
9. Deterministic replay, immutability, deep alias, installed C17 consumption, focused
   regression, package metadata, and progress validation pass.
10. Claims remain false for sensor authenticity beyond declared provenance, perception
    completeness, automatic command cancellation, continuous online feedback,
    certified safety, hardware, deployment, runtime, and execution authorization.

## Claim boundary

ABI v251 will compare two evidence-bound analysis proposals. It will not subscribe to
sensors, authenticate a physical device by itself, cancel a controller command, form
a continuous feedback loop, or authorize robot execution.
