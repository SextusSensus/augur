# Round 464 preregistration: physical-transition sample

## Objective

Construct a content-addressed training/evaluation sample from canonically compatible
before and after physical-state snapshots, an exact elapsed time, and a typed observed
action record. Derive per-channel interval changes for shared state channels. This is
the first explicit data object for learning or testing nonvisual physical dynamics.

## Preregistered gates

1. independently validate and content-bind both snapshot bindings, the observed action
   record, and exact transition timing;
2. require common embodiment, action space, clock domain, state schema, and strictly
   increasing observation ticks;
3. pair an identical canonical set of state-channel keys and units across time;
4. compute nominal change and conservative interval change using checked finite
   arithmetic;
5. bind the action record by candidate, axes, units, values, source kind, and interval;
6. distinguish commanded, measured, simulated, and virtual action sources without
   treating any source as causal proof;
7. propagate unavailable or noncurrent parents as a typed empty transition;
8. reject crossed identity, schema drift, time mismatch, nonfinite arithmetic, hidden
   tails, malformed status, reserved fields, and aliases atomically;
9. expose deterministic C17 ABI v128 suitable for an open training-data pipeline while
   denying action authenticity, causal attribution, dynamics-model validity, safety,
   hardware approval, and execution authority.

## Claim boundary

Passing will produce a structurally valid paired transition observation. Temporal order
and action co-occurrence alone will not establish that the action caused the state
change or that the sample is representative of deployment conditions.
