# Round 279 preregistration: exact-assisted joint solver

## Question

Can the complete one-contact regime witnesses from Round 278 eliminate known
nonlinear-search abstentions without weakening any production certificate or
changing multicontact behavior?

## Intervention

For exactly one contact, construct the local operator already used by the joint
solver, enumerate the algebraic regimes, and add each compatible witness as a
deterministic nonlinear-solver start. All candidates must still pass the
unchanged final complementarity, radial-return, gap, dissipation, combined
energy, and energy-identity certificates.

No algebraic audit result is returned directly as a body state. Problems with
two or more contacts retain the existing search path.

## Frozen comparisons

- Hash and retain Round 278 evidence as the pre-intervention baseline.
- Replay its historical Round 277 case.
- Replay the same 500 one-contact population used in Round 278.
- Exercise a fresh broader one-contact population.
- Compare multicontact results against a hash-frozen copy of the pre-change
  Round 278 solver.

## Falsifiers

- The historical numerical-search abstention remains uncertified.
- Any Round 278 one-contact case abstains after exact assistance.
- Any accepted state violates the existing production certificates.
- The multicontact output differs from the frozen pre-change implementation.
- Permutation/frame behavior or fail-closed authority changes.
