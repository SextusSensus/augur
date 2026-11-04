# Round 392 preregistration: embodiment axis-mapping validation

## Objective

Validate that an ABI v55 intent schema maps bijectively onto a declared robot or virtual
embodiment interface, without yet issuing commands.

## Contract

An embodiment manifest binds embodiment, schema, interface revision, ordered logical
axes, actuator/channel identities, supported control modes, native units, and numeric
limits. A mapping is valid only when every intent axis maps exactly once, no target
channel is duplicated, mode and units match exactly, and each proposed value lies in its
closed declared interval.

## Gates

1. replay and byte-bind ABI v55;
2. match embodiment and schema identities exactly;
3. require a dimension-preserving bijection between intent axes and target channels;
4. reject duplicate/missing axes or channels and unknown interface revisions atomically;
5. require exact mode/unit compatibility with no implicit conversion;
6. accept exact lower/upper limits and abstain outside either limit;
7. manifest storage permutation leaves the canonical mapping byte-identical;
8. emit a validated mapping receipt but no device command or I/O operation;
9. deterministic, fixed-allocation, C17/package surface and false execution authority;
10. disclose calibration, device identity, limit-source, and hardware claim boundaries.

## Claim boundary

Passing will prove structural compatibility with a supplied embodiment manifest. It will
not prove manifest truth, calibration, device presence, actuator health, dynamic safety,
hardware approval, command timing, or execution authorization.
