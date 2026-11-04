# Round 617 multistep action-conditioned scene rollout: sealed progress

Status: sealed on 2026-08-17  
ABIs: v263 rollout / v264 sequence minimax bridge  
Package version: 2.23.0

ABI v263 carries a two-body physical state through as many as four declared actions.
Every step reconstructs ABI v261, binds its parent state and action, records contact,
momentum, energy, and uncertainty, and emits a new sealed child state. Optional fresh
object evidence may reconcile the next state without modifying any earlier predicted
state. ABI v264 reconstructs complete v263 sequences, joins each `rollout_id` to the
corresponding ABI v260 action candidate across all 32 exogenous scenes, and performs
unique robust minimax selection using the sequence's terminal physical consequence.

## Verification

- Strict MSVC warning-as-error full build passes; all registered tests pass 366/366
  in 814.33 seconds.
- The focused ABI v260--v264 causal decision chain passes 13/13.
- A three-step push-observe-stop rollout records exact parent/child lineage, one
  contact, one no-contact transition, one uncertainty-resolved transition, and one
  fresh observation reconciliation.
- Repeated contacts preserve total linear momentum to numerical tolerance and obey
  the per-step energy noncreation bound; a no-observation path has nondecreasing
  uncertainty.
- Replay is byte-identical; common time translation and proper rigid-frame rotation
  preserve the applicable physical results.
- Earlier predicted receipts remain immutable after a later observation corrects the
  current object state. Stale evidence, invalid time, broken action identity, and
  output aliases fail atomically.
- ABI v264 compares three complete two-step sequences over the full 96-cell minimax
  matrix. With initial state, target, scene matrix, and first action held fixed,
  replacing a later stop with a push moves the terminal object position to 4 m and
  changes the selected sequence from 71002 to 71001.
- A broad cost tie abstains, an unresolved rollout is excluded from the robust set,
  and certificate or candidate-identity tampering fails atomically.
- Installed exported-symbol C consumer builds with warnings as errors and runs from
  the relocatable package.
- All 263 installed public headers match source; nine source headers remain internal.
- ABI v263 header SHA-256:
  `9D57B07F71C927BA26585BA5214A32A59A0E8B47D31587BAB2A7E20A4347072A`.
- ABI v264 header SHA-256:
  `DEC857250FD0A28C4360F166D9B46117F3B14AFD43F5C63CECA299B724E67503`.
- Metadata reports package 2.23.0 and multistep ABIs v263/v264.

Score change: scientific direction 91% -> 92% (+0.05), robot physics 82% -> 83%
(+0.12), causal search 93% -> 95% (+0.16), persistent state 94% -> 96% (+0.20),
multi-object/contact dynamics 88% -> 90% (+0.20), and onboarding 93% -> 94%
(+0.02). Overall moves from 81.57% to **82.32%** (public shorthand 82%). Actual
training remains 2%; the formal training, production, safety, and hardware milestones
remain uncertified.

This establishes bounded analytical multi-step translational pair interaction and
sequence-level robust reasoning—not rotational impact/spin, simultaneous
multicontact, articulated/deformable physics, learned dynamics, calibrated
probability, long-horizon stability, safety certification, real-time control,
hardware validation, controller authority, or execution.

