# Round 554 live arbitrary-state-cell interval dynamics: preregistered plan

Status: preregistered  
ABI: v217

## Objective

Evaluate outward-rounded recursive Newton--Euler dynamics on one validated subcell of
the ABI v213 position--velocity state domain even when that subcell does not contain
the original nominal state. Recompute acceleration from the exact ABI v207 affine law,
retain the complete ABI v211 parameter/load box, and publish dimensioned generalized-
effort and transmitted-wrench enclosures for the cell.

This is the missing primitive for adaptive refinement beyond ABI v216's nominal-star
cover. It is a cell dynamics contract, not yet an adaptive partition policy or an
actuator-feasibility result.

## Mathematical domain

For every active joint `j`, the request supplies closed intervals

`Q'_j subseteq Q_j` and `V'_j subseteq V_j`,

where `Q_j,V_j` are the exact ABI v213 source intervals. Empty, reversed, non-finite,
or out-of-source intervals are invalid. The acceleration image is recomputed with
outward arithmetic from the matched ABI v207 law:

`A'_j = b'_j + g_q,j Q'_j + g_v,j V'_j`,

where the dynamics-coordinate bias `b'_j` is reconstructed from the sealed nominal
triple and the invariant affine gains. The ABI v214 interval recursive Newton--Euler
kernel is then evaluated on `Q'_j,V'_j,A'_j` and the full parameter/load box.

The original nominal effort need not belong to a non-nominal cell image. Consequently
the cell result must not reuse ABI v214's `nominal_effort_reproduced` claim. It instead
binds the original nominal certificate as lineage and publishes only cell enclosures.

## Required gates

1. Export a fixed-capacity C17 ABI v217 with explicit per-joint cell bounds and units.
2. Bind exact identities for ABI v214, v213, v211, v209, v208, v207, the uncertainty
   manifest, and the declared model/embodiment/action space.
3. Replay the original ABI v214 certificate byte-for-byte on the complete source box.
4. Revalidate ABI v207 entity/channel joins and reproduce every original ABI v213
   acceleration interval before accepting a subcell.
5. Reject subcells outside the source domain, missing/duplicate joints or witnesses,
   unit mismatches, non-finite arithmetic, stale identity, aliases, and malformed
   trailing records atomically.
6. Refactor the ABI v214 numerical propagation into one private shared kernel. ABI
   v214 and v217 must use that same implementation; copying the dynamics algorithm is
   forbidden.
7. Preserve ABI v214 byte output and all existing v214/v215/v216 tests after the
   refactor.
8. Evaluate arbitrary cells that exclude the original nominal in position, velocity,
   or both. No validation path may silently reinsert the nominal point.
9. Publish the exact accepted cell bounds, outward affine acceleration image, effort
   and body-wrench enclosures, trigonometric saturation count, widest witnesses, and a
   deterministic cell content identity.
10. Compare at least 1,000 generated non-nominal cells against direct physical samples
    for prismatic, revolute, serial, branched, and mixed systems, including cells that
    touch but do not cross the nominal hyperplane.
11. Prove isotonicity on nested cells within a registered outward-rounding allowance:
    a contained cell's published interval must not extend materially beyond its parent.
12. Include degenerate point cells and representably adjacent endpoints.
13. Pass Windows/Linux, installed C consumer, metadata, public-header parity,
    deterministic, warning-clean, ASan, and UBSan gates.
14. Keep actuator feasibility, exact reachable-set, full correlation, physical-
    parameter realizability, real containment, statistical coverage, calibration,
    feedback, collision, hardware, safety, deployment, runtime, and execution claims
    false.

## Falsification conditions

The round fails if ABI v214 changes byte-for-byte on an accepted existing input; if a
physical sample escapes a cell enclosure; if a non-nominal cell is rejected merely
because it excludes nominal effort; if the new path duplicates and diverges from the
v214 dynamics kernel; if a child extends materially outside its parent result; or if
the certificate implies that one cell is the complete reachable state.

## Claim boundary

Passing will establish declared-model interval dynamics for an arbitrary validated
state subcell under the complete supplied parameter/load box. It will enable, but not
itself implement, adaptive effort--velocity correlation refinement. It will not prove
the cell is physically reached, that the boxes contain a real robot, or that any
action may be executed.
