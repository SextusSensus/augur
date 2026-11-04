# Round 285 preregistration: certified contact-solver router

## Policy

- `n <= crosscheck_limit`: run bounded and non-enumerative solvers; accept only
  when both certify and their endpoint velocities, normal impulses, and contact
  tractions agree within the cross-check tolerance.
- `crosscheck_limit < n <= bounded_contact_limit`: use the bounded solver first;
  if it abstains, try the non-enumerative solver.
- `n > bounded_contact_limit`: use only the non-enumerative solver.
- If required evidence is unavailable or inconsistent, return no state.

Defaults are cross-check through three contacts and bounded-first through five.
Every accepted response reports selected solver, attempted solvers, contact
count, comparison residual, and inherited physical certificates.

## Falsifiers

- A branch selects a solver contrary to policy.
- Cross-check disagreement returns a state.
- Both solvers abstain but the router advances bodies.
- Routing changes physical results under contact/world transformations.
- Certificate or authority fields are weakened or hidden.

Passing establishes a deterministic simulation integration contract, not robot
hardware approval, deadline guarantees, or universal solver completion.
