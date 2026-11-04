# Round 554 live arbitrary-state-cell interval dynamics: sealed progress

Status: sealed  
ABI: v217  
Date: 2026-08-16

## Result

ABI v217 evaluates the declared interval dynamics of any complete, validated
position--velocity subcell of an ABI v213 source box. The subcell may exclude the
original nominal position, nominal velocity, or both. Its acceleration image is
recomputed from the matched ABI v207 affine law with outward binary64 arithmetic,
and the complete ABI v211 parameter/load box is propagated through the same private
recursive Newton--Euler kernel used by ABI v214.

The shared-kernel refactor preserves the existing ABI v214/v215/v216 replay tests.
ABI v217 does not require nominal containment and deliberately leaves nominal-effort
reproduction false.

## Verification

- The complete source ABI v214 certificate is replayed byte-for-byte before a cell is
  accepted, and ABI v207 witnesses reproduce every source acceleration image exactly.
- Whole-source, lower, upper, position-only exclusion, velocity-only exclusion,
  both-coordinate exclusion, point, and representably adjacent cells pass.
- Nested cells remain inside parent effort bounds within the registered eight-ULP
  outward-replay allowance.
- One thousand generated non-nominal cells contain 17,000 direct acceleration and
  inverse-dynamics samples: 800 prismatic cells and 200 revolute cells.
- Fixed serial, branched, and mixed revolute/prismatic trees exercise multibody
  recursion and complete joint mapping.
- Stale identity, out-of-source bounds, wrong units, non-finite values, malformed
  trailing records, and aliases fail atomically. Repeated certificates are
  byte-identical.

## Platform and packaging evidence

- Windows MSVC: 252/252 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 container: 253/253 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v217 tests pass with leak detection and halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v217 on both platforms.
- All 216 installed public headers match source on both platforms.
- ABI v217 public-header SHA-256:
  `D99543982A107D51779822B2008F562CC36EFCA9546145CBAE933141AA4BE712`.

## Preserved boundary

ABI v217 proves inclusion for the supplied declared cell and parameter/load box. It
does not prove that the cell is reachable, that the source boxes contain a real robot,
or that the interval hull is tight. It does not preserve all state/effort/velocity or
parameter correlations and does not evaluate an actuator. Physical realizability,
statistical coverage, calibration, feedback, collision freedom, hardware approval,
safety, deployment, runtime, and execution authority remain unproved and false.
