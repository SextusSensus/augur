# Round 396 preregistration: continuous actuator derating envelope

## Objective

Intersect ABI v59 generalized-force demand with continuous actuator capacity derated by
bounded electrical, thermal, supply, and transmission evidence.

## Mathematical contract

For each channel, derive a conservative continuous output-force interval from motor
constant, current limits, gear/transmission interval, efficiency interval, supply-voltage
constraint, winding resistance, and thermal derating factor. Validate full containment of
ABI v59 demand inside that capacity. Every derating mechanism must be explicit.

## Gates

1. replay and byte-bind ABI v59;
2. bind actuator model, revision, electrical/thermal sample, channel, embodiment, units,
   and provenance;
3. propagate bounded motor constant, current, transmission, and efficiency intervals;
4. apply voltage/back-EMF and continuous thermal derating without midpoint shortcuts;
5. require explicit presence declarations for electrical, thermal, supply, and
   transmission terms;
6. require one unique actuator record per dynamics channel;
7. accept complete force containment and abstain on any possible capacity exceedance;
8. reject malformed, nonfinite, physically invalid, missing, duplicate, stale, or
   identity-mismatched evidence atomically;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose steady-state, transient, saturation, thermal-model, and hardware boundaries.

## Claim boundary

Passing will establish compatibility with supplied continuous derated actuator bounds. It
will not establish transient peak capacity, thermal-model truth, drive-controller
behavior, battery dynamics beyond declared supply bounds, device health, hardware
approval, command delivery, or execution authorization.
