# Round 559 live split-bound-reduction lookahead: sealed progress

Status: sealed  
ABI: v222  
Date: 2026-08-16

## Result

ABI v222 recursively byte-replays ABI v218 through ABI v221 and replaces proxy split
selection with exhaustive one-step midpoint evaluation. At every attempted step it
enumerates `leaf count x active joint count x 2` coordinate candidates. Each valid
candidate replaces one leaf by two ABI v217/ABI v215-evaluated children while every
unchanged leaf remains in the counterfactual global maximum.

The selected candidate minimizes the counterfactual global ratio, then uses exact
reduction, leaf identity, coordinate joint, and position-before-velocity ties. The
realized partition must reproduce the predicted bound and reduction exactly.

## Verification

- In the registered construction, two selected splits reduce the global ratio from
  approximately 1.25 to 0.80 using three leaves. This is below the approximately 0.893
  four-leaf result from ABI v218, ABI v220, and ABI v221.
- The next attempted step exhaustively evaluates six candidates and stops on zero
  actual one-step reduction. This is explicitly not called convergence.
- The constructed attempt accounts for 2, 4, and 6 candidates across its three
  attempted steps. Valid plus invalid equals enumerated at every step.
- Twenty generated trajectories contribute forty explicitly counted candidates: ten
  prismatic and ten revolute. Their equal-budget bounds equal all three prior policies;
  no favorable subset is selected.
- Fixed serial, branched, and mixed revolute/prismatic systems pass.
- Successful predictions reproduce realized bounds byte-exactly. Repeated
  certificates are byte-identical. Stale cohort identity, reserved data, excessive
  budget, and output aliasing fail atomically.

## Platform and packaging evidence

- Windows MSVC: 262/262 tests pass warning-clean.
- Linux Ubuntu 24.04/GCC 13.3 container: 263/263 tests pass warning-clean.
- Focused ASan+UBSan: 2/2 ABI v222 tests pass with leak detection and
  halt-on-error.
- Independent installed-SDK consumers and metadata report ABI v222 on both
  platforms.
- All 221 installed public headers match source on both platforms.
- ABI v222 public-header SHA-256:
  `E9DAF02BA902A7EB859AB25A43942D0920029071727FDEB58028533D8F2676F5`.

## Preserved boundary

The optimality statement covers only the finite one-step representable-midpoint set.
Zero immediate reduction is not convergence and can conceal a profitable multi-step
sequence. Multi-step optimality, universal dominance, exact reachability, full
correlation, real containment, calibration, feedback, collision freedom, runtime,
hardware, safety, deployment, and execution authority remain unproved and false.
