# Round 520 preregistration: terminal-lineage-qualified promotion gate

## Objective

Compose ABI v183 terminal-lineage renewal evidence with the existing promotion
decision chain, clearing only persistence, non-reuse, and cluster-remediation blockers
that are proven for the same stratum and exact evidence lineage.

## Scientific necessity

ABI v183 reports research-evidence eligibility but intentionally grants no action or
execution authority. A separate gate is required to demonstrate that renewed lineage
evidence changes only the blockers it actually resolves and cannot erase unrelated
coverage, calibration, dynamics, uncertainty, freshness, feasibility, or safety
failures.

## Preregistered gates

1. bind ABI v183 certificate and summary by exact content identity;
2. bind the pre-renewal promotion certificate and its blocker vector;
3. clear only the declared persistence/non-reuse/cluster blockers for strata marked
   renewal-eligible by ABI v183;
4. preserve every unrelated blocker bit exactly;
5. keep a complete negative stratum blocked without converting it to abstention;
6. reject stale, cross-run, resealed, reordered, or policy-inconsistent joins;
7. reject partial capacities, reserved fields, aliases, and mutated inputs atomically;
8. distinguish unavailable upstream evidence from output-capacity abstention;
9. remain byte-deterministic; and
10. deny controller, runtime, hardware, safety, policy, and execution authority.

## Planned controls

The positive control will use the exact Round 519 positive certificate. A blocker-
preservation control will add unrelated failures and require them to survive bit for
bit. A lineage-negative control will supply a valid promotion input with an older or
different ABI v183 certificate and require rejection rather than blocker clearing.

## Claim boundary

Passing will establish a narrowly qualified research-promotion decision. It will not
establish physical safety or authorize an action. Runtime publication and hardware
execution remain behind their existing independent gates.

