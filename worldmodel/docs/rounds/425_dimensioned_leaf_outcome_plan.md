# Round 425 preregistration: dimensioned scenario-leaf outcomes

## Objective

Attach bounded, dimensioned outcome intervals and constraint-violation indicators to each
leaf of an accepted logical ABI v88 exact scenario measure, without yet aggregating them
into an optimization objective.

## Required semantics

Each active quantity must declare a quantity ID, SI dimension exponents, lower and upper
bounds, cost direction, and provenance. Each leaf must bind its transition ID and exact
ABI v88 measure identity. Constraint indicators must be derived from declared limits,
not supplied as trusted booleans.

The exponent order is the seven-base SI vector `(m, kg, s, A, K, mol, cd)`. The first
registry is fixed as follows: position error `(1,0,0,0,0,0,0)`, velocity magnitude
`(1,0,-1,0,0,0,0)`, force exposure `(1,1,-2,0,0,0,0)`, impulse exposure
`(1,1,-1,0,0,0,0)`, energy `(2,1,-2,0,0,0,0)`, and dimensionless terminal loss
`(0,0,0,0,0,0,0)`. Quantity kind and exponent vector must agree exactly.

Round 425 uses nonnegative magnitude/loss quantities and two monotonic cost directions:
increasing cost equals the supplied interval; decreasing cost negates and reverses it.
An upper safety limit produces `violation_possible = upper > limit` and
`violation_certain = lower > limit`. Equality is admissible.

## Gates

1. represent at least position error, velocity magnitude, force/impulse exposure, energy,
   and terminal task loss as separate dimensioned quantities;
2. reject unit mixing, nonfinite/reversed intervals, undeclared quantities, duplicate
   leaf/quantity pairs, incomplete leaves, and stale measure identity atomically;
3. derive conservative lower/upper cost intervals from monotonic quantity mappings;
4. derive constraint-violation possibility and certainty from interval-limit relations;
5. preserve leaf and quantity permutation identity;
6. propagate physical-tree abstention and prohibit aggregation authority;
7. expose deterministic C17/package ABI v89 and pass the full dependency suite;
8. retain no learned calibration, runtime, hardware, safety, or execution authority.

## Claim boundary

Passing will prove dimensionally coherent outcome attachment for supplied scenario leaves.
It will not prove outcome prediction accuracy, aggregate risk, select an action, or
authorize deployment.
