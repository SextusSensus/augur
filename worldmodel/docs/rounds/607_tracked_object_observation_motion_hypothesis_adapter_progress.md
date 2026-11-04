# Round 607 tracked-object observation adapter: sealed progress

Status: sealed on 2026-08-17  
ABI: v252  
Package version: 2.11.0

ABI v252 converts sensor-independent, already-associated tracked-object states into
the ABI v249 moving-sphere hypotheses used by collision, schedule, and revalidation
reasoning. It propagates position to a common reasoning time and conservatively
inflates uncertainty from the largest eigenvalues of declared position and velocity
covariances plus explicit model residuals.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v252 layout, integration, and invariance tests: 3/3 passed.
- Focused ABI v244--v252 reasoning chain: 25/25 passed.
- Diagonal and correlated PSD covariance, common-time propagation, confidence and
  residual monotonicity, crossing-object revalidation, invalid covariance, future
  timestamps, inactive tracks, identity mismatch, and alias refusal pass.
- Time translation, common rigid-frame rotation including covariance, observation
  permutation, and residual monotonicity preserve the declared semantics.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 251 declared public headers are installed and byte-identical to source; nine
  additional source headers are intentionally internal.
- ABI v252 header SHA-256:
  `B8102D444F6667157D60B658FDEF484B288A6C17CC5171F650D6551CFEFC4CCA`.
- Package metadata is valid JSON and reports package 2.11.0 and ABI v252.

Score change: perception integration 20% -> 30% (+0.50 weighted), persistent
environment state 73% -> 76% (+0.30), multi-object/contact/agent dynamics 55% -> 57%
(+0.20), simulator/hardware integration 35% -> 38% (+0.15), end-to-end benchmarks
81% -> 84% (+0.12), and product onboarding 80% -> 82% (+0.04). Overall moves from
70.51% to **71.82%** (public shorthand 72%). Actual training remains 2%; the formal
60% training milestone remains uncertified.

This is not raw perception. It assumes that an upstream system supplied associated
tracks and meaningful covariances. It does not establish sensor calibration,
association correctness, covariance calibration, authenticity, learned behavior,
safety certification, hardware validity, runtime control, or execution authority.
