# Round 114 Plan: Dynamic Receding-Horizon Execution

Date preregistered: 2026-08-09  
Status: controller, comparisons, selection, and gates frozen; no episode run

Round 114 tests realized behavior, not offline prediction. The accepted Round
113 physical checkpoint is frozen. At every replan, it receives only observed
robot/object geometry, observed object velocity, the identified mechanism
latent, and candidate action programs. It predicts displacement, terminal
velocity, and impulse. A separate dimensioned objective converts those physical
predictions to costs. Goals never enter the physical model.

The controller chooses among the twelve fixed programs, executes a prefix of
length `{1,2,4}` through the independent planar dispatch supervisor, observes
the resulting state, and replans until ten actions have executed. Prefix length
is selected using only source frictions, source velocities, three frozen
geometries, and four goals.

Four policies are compared under identical initial conditions:

1. **dynamic replan:** observed velocity is supplied at every replan;
2. **stationary replan:** the same checkpoint receives zero velocity;
3. **fixed program:** dynamic ranking occurs once and the chosen program runs;
4. **idle:** no commanded motion.

After source selection, the chosen prefix is evaluated over all twelve source
geometries. The untouched authority audit uses only the joint held-out
friction/orthogonal-velocity intersection from Round 113. Acceptance requires
at least 1% lower realized cost than stationary replanning, 3% lower than the
fixed program, and 10% lower than idle on both source and untouched populations.
Every dispatch must be supervised and permitted, kinetic energy must remain
below 20 J, all inputs and outputs must be finite, immutable lineage and fresh-
process reproducibility must pass, and oracle outcomes must never enter ranking.

Passing would establish bounded simulator closed-loop advantage for the frozen
candidate library. The supervisor is not safety-rated and no hardware or
deployment authority is claimed.
