# Round 262 Plan: Branch-Complete Frictional-Impact Evidence

Round 261's solver repairs the physical regression but its random-only coverage
set omits the separately constructed `grid` case. Round 262 changes no solver.
Record the SHA-256 hash of `src/frictional_pair_impact_precision.py` and evaluate:

- 64 symmetric slip cases whose exact optimum lies on distinct angular grid
  points and must select `grid`;
- 64 symmetric slip cases offset by `0.37` grid cells and required to select
  `refined` with objective improvement beyond the stored tie tolerance;
- 32 interior stick cases required to report `not_applicable`;
- the same seeded 1,000 supported full-coupling population as Round 261;
- 100 independent 65,536-angle slip oracles.

Retain Round 261 thresholds for symmetric reduction (`2e-10`), restitution and
Coulomb (`2e-10`), passivity (`2e-10`), dense objective agreement (`2e-9`), and
symmetry/scaling (`2e-9`). Preregister exact branch counts, tie/refinement
inequalities, unchanged source provenance, physical population laws, oracle
agreement, replay, paradox/refusal, work accounting, and nongranting authority.
Round 261 remains historically negative regardless of this result.
