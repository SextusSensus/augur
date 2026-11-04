# Round 465 preregistration: interval finite-difference dynamics baseline

## Objective

Build the first explicit nonvisual dynamics baseline from ABI v128. Estimate a local
per-channel rate interval by dividing the observed change interval by exact positive
elapsed time, then perform an interval Euler prediction over a caller-declared exact
positive horizon while retaining the sample's action conditioning.

For continuous channels,

\[
\dot X=\frac{\Delta X}{\Delta t},
\qquad
X_{k+1}=X_1+h\dot X.
\]

Binary contact-mode channels will be carried as discrete state rather than divided as
continuous quantities.

## Preregistered gates

1. independently validate and content-bind ABI v128 and a canonical exact prediction
   horizon;
2. require a valid transition and exact positive elapsed duration;
3. compute finite nominal rates and conservative rate intervals with outward-consistent
   endpoint arithmetic;
4. map state quantity units to dimensionally explicit rate units;
5. predict continuous-state nominal values and intervals with interval Euler arithmetic;
6. preserve binary contact activity as a discrete mode with no fabricated derivative;
7. retain candidate, observed action, source kind, embodiment, action space, and clock
   lineage as conditioning variables;
8. reject unavailable input, zero/noncanonical horizons, incompatible quantities,
   nonfinite/overflow arithmetic, hidden tails, malformed status, reserved fields, and
   aliases atomically;
9. expose deterministic C17 ABI v129 while denying stationarity, causal identification,
   physical-law completeness, learned-model validity, multistep stability, safety,
   hardware approval, and execution authority.

## Claim boundary

Passing will establish a mathematically consistent local constant-rate predictor under
interval uncertainty. It will be a baseline world model, not evidence that real dynamics
are constant, causal, stable, or accurately identified.
