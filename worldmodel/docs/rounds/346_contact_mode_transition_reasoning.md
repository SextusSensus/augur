# Round 346: contact-mode transition reasoning

## Result

Accepted with bounded scope: **PASS, 10/10 gates for the declared block-diagonal
contact-space model**. The canonical evidence is
`data/round-346-contact-mode-transition-reasoning.json`.

## Hybrid-mode result

ABI v16 classifies separated, approaching, impact-stick, impact-slip, sustained-
stick, sustained-slip, separating, and uncertain contact. Classification uses
sigma-expanded intervals for signed gap and contact-frame velocity. An interval
that crosses incompatible boundaries produces `UNCERTAIN`; it cannot become stable
support.

For a determinate impact with normal effective mass `mn`, isotropic tangential
effective mass `mt`, pre-impact contact velocity `(vt, vn)`, restitution `e`, and
friction `mu`, the exact declared-model impulse is

`jn = -(1+e) mn vn`,

`jt = projection_{||j|| <= mu jn}(-mt vt)`.

This is the maximum-dissipation solution for one block-diagonal isotropic contact-
space block. Eighty randomized two-contact batches agree exactly with an independent
closed-form implementation; maximum observed error is `0`. The largest kinetic-
energy change is `-0.231668 J`, so every sampled impact is passive.

Persistent support requires repeated determinate sustained modes for a declared
dwell time. A `0.2 s` dwell is invariant under four `0.05 s` subdivisions; zero
elapsed time adds no dwell. Separation resets dwell, and reacquisition restarts at
`0.1 s`. A dedicated selector copies only determinate `stable_support=true` records
into ABI-v15 support structures and fails without writing if a mode is uncertain.

During implementation, review found that the first recurrence accumulated dwell
only after support was already stable, making a positive threshold unreachable.
This was corrected before sealing by accumulating consecutive sustained modes.

ABI-v16 policy/observation/state/result/summary sizes are
`80 / 152 / 48 / 144 / 64` bytes. Sampled median/p99 evaluation is
`5.9 / 18.249 us`; this is not WCET.

## Claim boundary and retained negative result

The native observation declares one normal and one isotropic tangential effective
mass per contact. It does not carry off-diagonal contact mobility, so its batched
contacts are independent blocks. Therefore this round does **not** establish a
general simultaneous multi-contact rigid-body impact solution. Coupled spatial
mobility, anisotropic tangent response, and near-singular simultaneous impacts are
preregistered for Round 347 rather than silently approximated.

It also does not establish sensor, terrain, compliance, parameter, controller,
real-time, hardware, deployment, or authority truth. All results remain proposal-
only and runtime/hardware/execution false.
