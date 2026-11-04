# Round 598 plan: physical grasp trajectory decision

Status: preregistered before implementation

## Objective

Turn ABI v242 candidate analysis into a bounded decision boundary. ABI v243 must
independently analyze two to four supplied grasp trajectories, exclude every
physically nonviable candidate, compare the survivors under a declared dimensionless
goal/risk functional, and either select exactly one candidate or abstain.

Selection is a recommendation for a later controller. It must never imply motor
execution, collision freedom, safety approval, or observed success.

## Decision functional

For candidate $k$, ABI v242 provides trajectory viability, worst step/contact
utilization $u_k$, and accumulated dissipative work $D_k$. The caller supplies a
dimensionless nonnegative task cost $g_k$, nonnegative weights $w_g,w_u,w_d$, and an
energy reference $E_0>0$. A viable candidate receives

$$
J_k=w_g g_k+w_u u_k+w_d\frac{D_k}{E_0}.
$$

Nonviable candidates have $J_k=+\infty$ and cannot win even if their caller-supplied
goal cost is lower. The minimum finite cost wins. Ties within a declared nonnegative
dimensionless tolerance are resolved first by lower peak utilization, then lower
dissipation, then an explicit unique integer priority. Candidate identifiers are
lineage, not an implicit utility ordering.

## Acceptance gates

1. C17 layout consumer reports ABI v243 for two to four bounded candidates.
2. Between two viable candidates, lower declared total dimensionless cost wins.
3. A lower-goal-cost candidate that separates, slips when stick is required, or fails
   wrench resistance is excluded in favor of a viable candidate.
4. If every candidate is nonviable, the result abstains with no selected candidate.
5. Weight changes produce the analytically expected goal-versus-utilization tradeoff.
6. Exact/tolerance ties follow utilization, dissipation, and explicit-priority order.
7. Every nested v242 analysis is recomputed from the supplied request and its request,
   input, base-template, and certificate identities are retained.
8. Common rigid rotation of every candidate preserves admissibility, scores, and the
   selected priority/candidate identity.
9. Candidate permutation preserves the selected candidate identity when priorities
   remain attached to candidates.
10. Duplicate candidate IDs/priorities, invalid weights/reference/tolerance/task cost,
    malformed nested requests, non-finite values, reserved fields, and aliasing fail
    atomically; physical nonviability is an accepted abstention/exclusion, not an ABI
    error.
11. Deterministic replay, input immutability, strict MSVC tests, ABI v227–v243 focused
    compatibility, installed C17 consumer, and public-header parity pass.
12. Output flags deny candidate generation, perception, observed-state mutation,
    controller authority, collision freedom, safety, hardware, deployment, runtime,
    and execution.

## Claim boundary

This is a bounded decision over caller-supplied candidates and declared costs. It is
not task planning, trajectory generation, utility learning, sensor authentication,
closed-loop control, or real-world authorization. A later layer must generate
candidates and an independent supervisor must revalidate state, timing, collision,
and safety before any command can execute.
