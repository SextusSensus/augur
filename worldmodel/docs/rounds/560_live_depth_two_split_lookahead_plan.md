# Round 560 live depth-two split lookahead: preregistered plan

Status: preregistered  
ABI: v223

## Objective

Audit ordered two-split midpoint sequences when ABI v222 finds no profitable
single-step split. Permit the first split to have zero immediate reduction only when
an exhaustively evaluated second split produces a positive net reduction from the
original global bound.

## Required gates

1. Consume and byte-replay complete ABI v218 through ABI v222 evidence.
2. Trigger depth-two search only when ABI v222's complete one-step candidate set has
   zero best reduction and at least two leaf-budget slots remain.
3. Enumerate every valid ordered first split and every valid second split in its
   resulting partition; retain all unchanged leaves in both counterfactual maxima.
4. Publish outer candidates, inner candidates, total ordered pairs, invalid pairs,
   tied-best pairs, and the selected two-split sequence.
5. Rank by smallest final global ratio, greatest net two-step reduction, smallest
   intermediate ratio, then the registered leaf/joint/dimension identity order for
   both splits.
6. Require predicted intermediate and final partitions to reproduce both realized
   bounds exactly.
7. Stop distinctly on budget, no representable pair, or zero net two-step reduction;
   never call a depth-two plateau convergence.
8. Include a constructed case where every first split is flat but at least one ordered
   pair improves, plus a case where exhaustive depth two remains flat.
9. Compare generated prismatic, revolute, serial, branched, and mixed systems without
   filtering outcomes; pass warning-clean Windows/Linux, installed C consumer,
   metadata, public-header parity, deterministic, atomic, ASan, and UBSan gates.
10. Keep depth-three-and-beyond optimality, universal dominance, exact convergence,
    exact reachability, full correlation, real containment, calibration, feedback,
    collision, hardware, safety, deployment, runtime, and execution authority false.

## Falsification conditions

The round fails if any valid ordered pair is omitted, a positive first split is routed
through the fallback, unchanged leaves are excluded, a predicted bound differs from
realization, or a two-step plateau is represented as convergence.

## Claim boundary

Passing will establish exhaustive optimality over the registered finite ordered
two-midpoint sequence set at a one-step plateau. It will not establish optimality for
deeper trees or safe execution on hardware.
