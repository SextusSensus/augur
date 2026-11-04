# Round 711 nested-domain training corpus

Round 711 completes the broader training-only physical corpus required after static task-wise correction failed to generalize. It does not increase the verified research-to-product percentage because no candidate trained from this corpus has yet passed fresh closed-loop decision gates.

Six disjoint simulator seed domains were collected. Each domain contains 12 episodes for each of PickCube, PushCube, and PegInsertionSide. Every initial state branches through eight first actions and eight second actions, producing 2,304 terminal action pairs per domain and 13,824 pairs overall.

Every domain independently passed 16 of 16 checks covering tensor and manifest identity, seed inventory, evaluation-seed exclusion, complete 8 by 8 branch inventory, exact action regeneration, exact edge features, recomputed prospective utilities, reset/replay equality, finite values, branch consistency, firewall state, and zero hardware dispatch.

The aggregate contains:

- 6 physical seed domains;
- 216 independent initial states;
- 1,728 first-action branches;
- 13,824 two-action terminal outcomes;
- 4,608 outcomes per task;
- 2,304 outcomes per domain.

Aggregate verification passed 15 of 15 checks (`ea5ecd5171c129f47815fe9e0209d0fa522feda08ad4039178097557c40295f3`). It proves unique domain/task/episode/action-pair keys, balanced domains and tasks, disjoint domain seeds, exact source bindings, and an intact evaluation firewall.

Recursive baseline predictions and residual targets were then materialized for every pair. Target verification initially rejected an invalid verifier comparison between prospective utility labels and a terminal-only utility helper. No data was modified. The verifier was corrected to require bit-exact lineage from the independently physics-verified source labels. Final target verification passed 13 of 13 checks (`e1d921869aca48c4adc33f845f182fad0fb978838a9e7c5187e8d7889c9bf5a5`).

Nested-domain training is now authorized. The outer unit must be an entire seed domain, not randomly mixed rows. A candidate must demonstrate task-wise safety across every held-out domain and retain a recursive fallback before any new development evaluation can be opened. Prior development evaluations and protected Round 684 remain forbidden.
