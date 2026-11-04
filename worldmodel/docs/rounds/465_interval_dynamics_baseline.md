# Round 465: interval finite-difference dynamics baseline

## Result

PASS. ABI v129 implements the first explicit nonvisual world-model predictor in this
build. From a valid action-conditioned transition it estimates a local interval rate
and performs interval Euler prediction:

\[
\dot X=\Delta X/\Delta t,
\qquad
\widehat X(t+h)=X_1+h\dot X.
\]

For the focused continuous channel, \(\Delta t=1/2\),
\(\Delta X=[0.05,0.45]\), and \(h=1/4\). The resulting nominal rate is \(0.5\),
the rate interval encloses \([0.1,0.9]\), and the predicted state interval encloses
\([0.375,0.775]\) around nominal \(0.575\).

Lower floating-point endpoints are expanded toward negative infinity and upper
endpoints toward positive infinity with directed `nextafter` operations. Binary contact
activity is carried as a discrete mode with an explicit zero/no-rate unit rather than
being misrepresented as continuous dynamics.

## Dimensional mapping

- radians become radians per second;
- metres become metres per second;
- radians per second become radians per second squared;
- metres per second become metres per second squared;
- dimensionless orientation components become per-second rates;
- newtons become newtons per second;
- binary contact state remains discrete.

## Evidence

- Native C/C++ suite: 132/132 passed.
- Focused ABI v129 verifier: all ten gates passed.
- All 17 continuous channels and one discrete contact channel were classified correctly.
- Candidate, action source, axes, units, value intervals, embodiment, action space, and
  clock remain explicit conditioning lineage.
- Unavailable transitions, forged exact duration, noncanonical/zero horizons,
  incompatible dimensions, nonfinite or overflowing predictions, hidden tails,
  reserved fields, and aliases reject atomically.
- Installed package version 1.29.0 exposes ABI v129 to strict C17 consumers.

Machine-readable evidence is in `data/round-465-interval-dynamics-baseline.json`.

## Claim boundary

This is a mathematically consistent local constant-rate interval predictor. It does not
prove constant dynamics, stationarity, causal identification, physical-law completeness,
learned-model validity, multistep stability, safety, hardware readiness, or execution
authority.
