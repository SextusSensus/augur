# Round 602 plan: continuous swept robot-environment collision gate

Status: preregistered before implementation

## Objective

Compose ABI v246 position-consistent robot paths with declared robot link capsules,
self-collision exclusions, and structured static environment obstacles. A candidate
may remain recommended only when a conservative continuous-time cover proves required
clearance throughout every path interval; unresolved coverage must abstain rather than
be labeled collision-free.

## Mathematical contract

For link capsule $L_i(q(t))$ and obstacle primitive $O_m$, require

$$
\inf_{t\in[t_j,t_{j+1}]} d(L_i(q(t)),O_m) > c_{im},
$$

where $c_{im}\ge0$ is declared clearance. Each interval is covered by endpoint
geometry plus a conservative displacement radius derived from joint displacement,
kinematic-chain geometry, and an explicit remainder bound. A pair is certified only
when its lower distance bound exceeds clearance. Otherwise the interval is subdivided
within a declared finite budget; exhaustion produces unresolved abstention.

The same mechanism applies to non-exempt robot-link pairs. Exempt adjacent/declared
pairs are explicit model inputs, not inferred silently.

## Acceptance gates

1. ABI v247 C17 layout, strict build, install, metadata, and header parity.
2. Exact semantic identity binding for v244/v245/v246, robot/embodiment, kinematic
   model, environment snapshot, obstacle, link, interval, and refinement lineage.
3. Analytic point/capsule, capsule/capsule, sphere, and axis-aligned-box distance
   fixtures match independent reference calculations.
4. A collision-free path with positive clearance is certified; endpoint, interior,
   grazing, and self-collision counterexamples are excluded with earliest witnesses.
5. A case safe at both endpoints but colliding in the interval is detected by the
   continuous cover, demonstrating that node-only checks are insufficient.
6. Insufficient subdivision/remainder evidence produces unresolved abstention, never
   a collision-free claim.
7. Tightening clearance cannot turn a rejected path accepted; rigid common-frame
   transforms and entity/link ordering preserve the result.
8. Valid nine-to-17-node refinement preserves the continuous result and cannot erase
   a previously witnessed collision.
9. Candidate filtering retains the global cost/tolerance and physical secondary
   ranking semantics; all invalid candidates abstain.
10. Deterministic replay, immutability, finite geometry, duplicate IDs, inactive data,
    reserved fields, deep alias, and atomic-output refusals pass.
11. Focused predecessor/current regression and progress validation pass.
12. Claims remain false for unmodeled/moving obstacles, perception completeness,
    acceleration/effort feasibility, feedback, real calibration, certified safety,
    hardware, deployment, runtime, and execution.

## Claim boundary

A positive certificate will establish continuous collision clearance only for the
declared robot geometry, static obstacles, path interpolation/remainder model, pair
exemptions, and finite covered horizon. It will not prove that perception found every
real obstacle, predict moving agents, establish dynamic trackability, certify a safety
system, or authorize hardware execution.
