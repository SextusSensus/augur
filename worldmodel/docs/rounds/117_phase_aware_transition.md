# Round 117: Depth-Balanced Phase-Aware Transition

Date: 2026-08-09  
Result: **rejected; 5/8 gates passed**  
Evidence: `data/round-117-phase-aware-transition.json`

Round 117 trained one shared transition correction on 6,480 source rows balanced
equally across depths 0, 4, and 8. The strict payload added valid chunk length;
the feature map interacted progress and chunk length with the accepted contact,
state, action, and mechanism basis. Four ridge/absolute-consistency candidates
were selected only through whole-friction source folds. Runtime isolation,
population balance, phase semantics, lineage, refusals, and reproducibility
passed.

No candidate was feasible. Ridge `10`, absolute weight `1` was retained
diagnostically because it minimized worst-depth ranking regret. Its results were:

| Partition | Depth 4 physical/regret/rho | Depth 8 physical/regret/rho | Depth 10 physical/regret/rho |
|---|---|---|---|
| Source | 0.41341 / 0.16909 / 0.34221 | 3.35281 / 0.24159 / 0.11214 | 8.64257 / 0.24006 / 0.16907 |
| Held-out velocity | 0.24427 / 0.07782 / 0.57194 | 1.92740 / 0.28627 / 0.08295 | 3.95203 / 0.23782 / 0.06967 |
| Held-out friction | 0.21646 / 0.07669 / 0.59039 | 1.85555 / 0.28327 / 0.04672 | 4.09664 / 0.19228 / 0.11937 |
| Joint held-out | 0.21109 / 0.06659 / 0.58741 | 1.82345 / 0.28564 / 0.03341 | 4.37916 / 0.21170 / 0.12063 |

Phase awareness reduces later-depth error relative to Round 116, but an additive
linear correction around the frozen depth-zero predictor cannot repair its
later-state extrapolation. All four regularization candidates retain multi-unit
physical error and poor ordering, so expanding that grid is not justified.

No phase-aware transition authority is accepted. The next model must change its
physical anchor. For a chunk of duration `T`, use inertial persistence
`Δx_base = v_current T`, `v_base = v_current`, and zero contact impulse, then
learn bounded action/contact/mechanism corrections. This baseline is dimensionally
valid at every depth and does not inherit a depth-zero terminal extrapolation.
