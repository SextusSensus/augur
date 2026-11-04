# Round 593 plan: native polyhedral force-closure ABI

Status: preregistered before implementation

## Objective

Implement the Round 589 dimensionless polyhedral Coulomb force-closure and external-
wrench resistance programs in public native ABI v238, then emit a content-bound ABI
v237 force-aware proposal without requiring Python.

## Numerical contract

ABI v238 constructs each primitive wrench

$$g_{ik}=[f_{ik};((p_i-c)\times f_{ik})/\ell]$$

from an oriented contact frame and an inscribed even-sided friction cone. Rank is
computed by pivoted elimination. Positive-span margin and capped external-wrench
utilization are solved by a bounded two-phase simplex over the same linear programs
as Round 589. No visual, learned, or heuristic proxy may replace those programs.

## Acceptance gates

1. C17 layout consumer reports ABI v238.
2. Native tetrahedral rank, positive-span margin, and scenario utilizations agree
   with the Python reference within declared tolerance.
3. Rigid rotation, translation, uniform scale, contact permutation, and replay pass.
4. Frictionless, rank-deficient, insufficient-cap, high-torque, and out-of-distance
   cases refuse stability/proposal as appropriate.
5. Non-orthonormal frames, invalid sizes/counts/tolerances, nonfinite values,
   force-cap mismatch, identity mismatch, reserved fields, and aliasing fail atomically.
6. Output includes an ABI v237 proposal whose force certificate, actor, object,
   action, observation, evidence, tick, and admissibility are content-bound.
7. Strict native tests, Python/native parity evidence, installed C consumer, and
   public-header parity pass.
8. The finite inscribed cone is explicit; exact circular-Coulomb, attachment commit,
   control, hardware, safety, and execution authority remain false.

## Bounds

The first portable ABI supports 2–8 contacts, 4–16 even cone sides, and up to eight
external wrench scenarios. These are resource bounds, not scientific claims about
all robot hands or grasp geometries.
