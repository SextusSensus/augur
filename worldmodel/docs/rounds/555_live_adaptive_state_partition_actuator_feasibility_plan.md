# Round 555 live adaptive-state-partition actuator feasibility: preregistered plan

Status: preregistered  
ABI: v218

## Objective

Build a deterministic finite partition that may repeatedly bisect any validated
state cell, evaluate every child through ABI v217, and test actuator constraints only
against the effort--velocity rectangle belonging to that same child. This removes ABI
v216's nominal-star stopping limitation while retaining a cover of the complete source
state box and the complete parameter/load uncertainty box in every leaf.

## Required construction

1. Replay ABI v216 and its complete ABI v215/v214 lineage before refinement.
2. Refactor ABI v215's pure fixed-cell actuator extrema calculation into one private
   shared kernel; ABI v215, v216, and v218 must not contain divergent copies.
3. Start from the complete ABI v213 position--velocity box and bisect a selected leaf
   at the representable midpoint of one selected coordinate. Children must be closed,
   nonempty, contained in their parent, and cover it without a gap.
4. Permit repeated splits on either side of the nominal hyperplane. No split rule may
   silently widen a child back to nominal.
5. Evaluate each leaf through ABI v217 and the shared actuator kernel, then aggregate
   robust feasibility, limiting witnesses, ratios, and exposure exactly once over the
   finite union.
6. Use a deterministic selection order based on the largest normalized leaf
   uncertainty contribution, followed by joint id, position before velocity, and leaf
   id. Stop explicitly on budget, representable unsplittability, or zero improvement.
7. Prove cover completeness, child-inside-parent geometry, leaf dynamics inclusion,
   actuator candidate completeness, and nonworsening worst ratio within a registered
   outward-rounding allowance.
8. Compare at least 1,000 generated leaves against direct physical dynamics and dense
   actuator oracles across prismatic, revolute, serial, branched, and mixed trees.
9. Include a constructed case requiring a second split away from nominal to improve
   or recover feasibility beyond ABI v216.
10. Pass warning-clean Windows/Linux, installed C consumer, metadata, public-header
    parity, deterministic, atomic-failure, ASan, and UBSan gates.
11. Keep exact reachability, full correlation, physical-parameter realizability, real
    containment, statistical coverage, calibration, feedback, collision, hardware,
    safety, deployment, runtime, and execution authority false.

## Falsification conditions

The round fails if leaves do not cover the source box; if a physical sample escapes a
leaf enclosure; if repeated non-nominal splitting is impossible; if refinement makes
the registered worst ratio materially worse; if exposure is advanced once per leaf;
if ABI v215/v216 byte behavior changes; or if an actuator result is represented as
permission to execute.

## Claim boundary

Passing will establish a conservative, adaptive finite-union actuator test for the
declared state and parameter/load boxes. It can reduce false rejection caused by
global Cartesian mixing, but finite rectangular leaves still lose correlation inside
each leaf and do not prove real-world truth or autonomous safety.
