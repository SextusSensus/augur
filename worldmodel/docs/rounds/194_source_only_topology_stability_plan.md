# Round 194 - Source-Only Topology Stability Selection Plan

## Objective

Replace the hand-frozen normalization scales and graph radii from Round 193
without reading target queries or transport outcomes.

## Robust scale estimator

For each source session and physical coordinate, compute the interquartile range
`IQR = Q_0.75 - Q_0.25`. The frozen coordinate scale is the median session IQR.
Every session and coordinate must have positive spread.

## Connectivity selection

Evaluate a preregistered increasing radius grid on the complete source set and
on every leave-one-session-out fold. A radius is stable only if all folds and
the complete set produce the same nontrivial connected-component count. Group
adjacent stable radii with the same count into persistence plateaus. Select the
interior grid point nearest the log-radius midpoint of the widest plateau.

## Density radius

For each source anchor, compute the distance to its `k`th nearest other source
anchor in the selected normalized geometry. Set the support radius to `1.05`
times the maximum of those distances. This guarantees source support for the
frozen minimum-neighbor requirement while exposing the worst local sparsity.

## Leakage and authority boundary

Selection consumes only content-bound source points, session identities, a
radius grid, and `k`. Query contexts, target labels, transport errors, actions,
and hardware state are forbidden. The selection artifact can parameterize a
shadow support graph but cannot activate or deploy a model.
