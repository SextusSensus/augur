# Round 193 - Topology-Aware Physical Support Plan

## Problem

An axis-aligned envelope accepts every point whose individual coordinates lie
inside their marginal ranges. This can falsely accept empty combinations and
bridges between disconnected embodiments.

## Support model

Represent every source context by the dimensionless vector

`z = (mass_ratio, friction_coefficient, geometry_ratio, actuator_load_ratio)`.

Normalize coordinate differences by frozen positive scales. Construct an
epsilon-neighborhood graph over source contexts using Euclidean distance in the
normalized space. Its connected components represent empirically connected
support regions.

A target is jointly supported only when:

1. at least `k` source anchors fall within a frozen support radius;
2. those local anchors belong to exactly one connected component;
3. the target is not a source identity and all coordinates are finite.

Marginal-box membership is reported separately and cannot substitute for these
conditions. Every source anchor must itself have at least `k` other local
neighbors, preventing isolated anchors from manufacturing support.

## Falsification

The fixture contains two disconnected source components. It tests supported
targets inside each component, a central hole whose four coordinates are all
inside their source marginal ranges, a bridge between components, a distant
point, source/target leakage, scale tampering, and execution-bearing records.

## Boundary

The graph is a finite-sample analytical support estimator, not proof of the true
physical support manifold. Radius and scale choices are frozen but not yet
learned from independent physical data. Classification can only abstain or
permit further shadow analysis; it grants no runtime or deployment authority.
