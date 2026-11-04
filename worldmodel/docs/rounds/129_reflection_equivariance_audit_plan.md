# Round 129 Plan: Reflection-Equivariance Audit

Date preregistered: 2026-08-09  
Status: **frozen before mirrored execution or prediction**

## Reflection contract

Reflect across the longitudinal axis:

- `(x,y) -> (x,-y)` for positions, velocities, displacements, and goals;
- `left_arc <-> right_arc`;
- longitudinal actions remain unchanged;
- friction, time, impulse magnitude, and longitudinal quantities remain fixed.

## Layered audit

1. Derive the action reflection map from exact command vectors.
2. Test whether each ten-action candidate has an exact reflected candidate.
3. For all external frictions, geometries, and programs, compare Round 126
   predictions from `+0.06 m/s` lateral states with predictions from exactly
   reflected states and action sequences.
4. Execute four-action original/reflected simulator branches from freshly reset
   mirrored states and measure substrate reflection error.
5. Verify objective cost symmetry and candidate-ranking symmetry.
6. Audit which Round 127 partitions contain genuine reflected state-goal pairs;
   do not treat same-velocity opposite goals as reflections.

No fitting, controller execution, threshold change, library modification, or
directional correction is permitted. Passing means exact, reproducible
localization. If the library is not reflection-closed, close it before imposing
model equivariance. If the substrate is asymmetric, repair or characterize it
first. If only the model violates reflection beyond substrate error, preregister
an equivariant model intervention.
