# Round 400: hybrid contact-mode reset tube

## Result

**PASS.** ABI v64 links two independently replayed ABI v63 local-mode tubes through one
guarded, bounded reset map and requires exact target-initial-set continuity.

## Evidence

- source mode `77` and target mode `88` are explicit and distinct;
- the complete source maximum tube must lie inside per-channel guard radii;
- interval reset matrices and additive residuals propagate position/rate/force radii with
  outward rounding;
- each reset radius must fit target residual domains and physical margins;
- the target controller's per-channel initial position/rate/force radii must equal the
  computed reset output exactly;
- reset-axis permutation produces a byte-identical channel-ordered receipt;
- guard uncertainty or unrelated target initial conditions yield abstention;
- missing/duplicate/unknown axes, malformed reset intervals/residuals, mode inconsistency,
  same source/target mode, and state mismatch fail atomically;
- no hardware approval, command delivery, device I/O, or execution authority;
- package 0.64 advertises ABI v64; native/C17 suite passes 67/67.

Implementation: `native/worldmodel_hybrid_mode_reset.cpp`. Verifier:
`experiments/400_hybrid_mode_reset_harness.py`. Machine receipt:
`data/round-400-hybrid-mode-reset.json`.

## Model disclosure

ABI v64 supports one transition and uses the source certificate's maximum finite-horizon
tube as the event set because ABI v63 does not expose an event-indexed endpoint. This is
conservative. The reset map operates separately on position, rate, and force radii with a
shared interval matrix. The event timestamp and clock domain are bound identities; guard
detection itself is supplied evidence.

## Claim boundary

ABI v64 does not prove guard detection truth, discover modes, validate undeclared impacts,
cover multiple or chattering transitions, verify controller implementation, approve
hardware, deliver commands, or authorize execution.

