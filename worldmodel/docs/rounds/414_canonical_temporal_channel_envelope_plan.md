# Round 414 preregistration: canonical temporal channel-envelope layer

## Objective

Canonicalize ABI v58 temporal interval envelopes as a typed parent of canonical ABI v77,
preserving physical rate/acceleration evidence and feasibility decisions.

## Contract

Encode status, dimension, duration unit and exact positive duration, envelope/provenance,
clock and state-sample identities, candidate/action space, and dimension-ordered tuples
`(channel, initial position interval, initial-rate interval, terminal-rate interval, target
interval, required-rate upper, required-acceleration upper, rate limit, acceleration
limit)`, plus child tuple

`(kind=calibrated_axis_transform, logical_abi=57, canonical_abi=77,
id=H(E_57(calibration)))`.

For a valid child, every channel appears exactly once in child order. All intervals and
bounds must be finite and ordered/nonnegative as applicable. The resolver binds exact
outward-rounded required bounds and recomputes rate/acceleration feasibility. Input record
order must not affect identity. Upstream abstention is zero-dimensional.

## Gates

1. replay static/moving initial-rate, permuted, rate violation, acceleration violation,
   boundary, and upstream-abstention ABI v58 receipts;
2. recompute and bind canonical ABI v77 child digest and target intervals;
3. bind duration/unit, clock/sample, channel, candidate and action-space identities;
4. validate finite ordered intervals, positive duration, and nonnegative limits;
5. recompute exact outward-rounded required-rate/acceleration bounds and feasibility from
   retained initial/terminal rate witnesses;
6. exclude inactive capacity and prove record-order-independent identity;
7. prove decode-resolve-encode idempotence and independent-allocation equality;
8. reject wrong child, malformed, duplicate, NaN/infinite and capacity failures atomically;
9. report variable parent and complete descendant graph sizes;
10. deterministic C17/package API with driver and execution authority false.

## Claim boundary

Passing will establish canonical ABI v58 over ABI v77 through v70. The envelope is a
single-piece linear interval certificate, not a controller, trajectory executor, driver,
hardware approval, command-delivery mechanism, or execution authorization.
