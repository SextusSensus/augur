# Round 619 plan: action-conditioned simultaneous multicontact scene

Status: sealed on 2026-08-17; preregistered before implementation  
Target ABI: v266

## Objective

Generalize ABI v265 from one rigid-body pair contact to one simultaneous scene-level
impact containing multiple bodies and contacts. The result must solve the contacts as
one coupled system so contact ordering cannot create or erase physical outcomes.

## Preregistered construction

Build one generalized velocity vector \(q\), contact Jacobian \(J\), inverse mass and
inertia operator \(M^{-1}\), and coupled mobility

\[
W=JM^{-1}J^\top.
\]

Solve all declared unilateral friction-cone impulses together, update every affected
body, and seal per-contact and per-body receipts. Robot action velocities enter the
same solve as exogenous body motion; unresolved contact geometry or uncertainty must
abstain before a causal transition is claimed.

## Gates

1. A one-contact scene reduces exactly to ABI v265.
2. A symmetric three-body/two-contact impact is invariant to contact/body ordering
   and conserves total linear and angular momentum.
3. Coupled resolution differs from an invalid sequential-contact construction in a
   preregistered challenge where ordering would otherwise affect the result.
4. Every accepted contact obeys complementarity and its Coulomb cone; total
   translational-plus-rotational energy does not increase beyond restitution bounds.
5. Common time translation, proper rigid-frame transformation, replay, quaternion
   sign equivalence, and uncertainty/contact-set monotonicity pass.
6. Duplicate/missing bodies or contacts, non-SPD inertia, invalid incidence, NaNs,
   overflow, tampering, and aliases fail atomically.
7. Strict build, installed C consumer, metadata/header parity, predecessor chain, and
   full regression gates pass.

## Claim boundary

This round targets one bounded simultaneous rigid-body impact solve. It will not
establish sustained contact, articulated/deformable dynamics, learned parameters,
calibrated probability, long-horizon stability, safety certification, real-time
control, hardware validation, controller authority, or execution.
