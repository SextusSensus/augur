# Round 618 plan: rotational action-conditioned rigid-body transition

Status: sealed; preregistered before implementation  
Target ABI: v265

## Objective

Extend the action-conditioned physical transition beyond translating point-mass
spheres. The next contract will represent rigid-body orientation, angular velocity,
center-of-mass inertia, off-center contact, and the coupled linear/angular impulse so
that a robot action can cause physically accountable object rotation.

## Preregistered construction

For contact offset \(r\), normal \(n\), inverse mass \(m^{-1}\), and world-frame
inverse inertia \(I^{-1}\), compute the contact effective mass and impulse \(j\), then
apply

\[
v^+=v^-+m^{-1}j,\qquad
\omega^+=\omega^-+I^{-1}(r\times j).
\]

Orientation must advance on the rotation group with a normalized quaternion; angular
momentum and kinetic-energy receipts must include translation and rotation. The
result remains analysis-only and fail-closed under unresolved geometry or uncertainty.

## Gates

1. A central impact reduces exactly to the translational ABI v261 result and creates
   no spin.
2. An off-center impact produces equal-and-opposite linear impulse and the expected
   angular impulse; total angular momentum about a common origin is conserved.
3. Restitution/friction constraints and total translational-plus-rotational energy
   bounds hold for every accepted contact.
4. Quaternion normalization, sign-equivalent orientation handling, common time
   translation, proper rigid-frame transformation, replay, and uncertainty
   monotonicity pass.
5. Non-positive mass, non-SPD inertia, invalid orientation, unresolved contact,
   NaNs, overflow, tampering, and aliases fail atomically or remain explicitly
   unresolved as preregistered.
6. Strict build, installed C consumer, metadata/header parity, predecessor-chain, and
   full regression gates pass.

## Claim boundary

This round targets one analytical rigid-body pair impact. It will not establish
simultaneous multicontact, articulated/deformable dynamics, learned parameters,
calibrated probability, long-horizon stability, safety certification, real-time
control, hardware validation, controller authority, or execution.
