# Round 715 epsilon-anchored lookahead result

Round 715 restricted corrected depth-two lookahead to candidates within 0.005 of the best one-step score. This repaired the catastrophic Round 714 behavior: epsilon-optimal rate rose to 0.9648, pooled advantage to 0.1079, and every task had positive mean advantage. Integrity verification passed 10 of 10 checks.

The candidate nevertheless failed two of ten G4 gates. Push mean regret was 0.00694 and Peg mean regret was 0.04063, above the required 0.005. One of 36 episodes also selected a constant action, so the all-episodes-nonconstant gate failed. Independent evidence is `3902b99c3e2a2b62d9db163af06942f806d05473e61a9b7747467c1eccec2b8a`.

The high epsilon-optimal rate alongside elevated mean regret shows that a small number of ranking errors dominate the remaining loss. Round 716 preregisters a coefficient-free safeguard: corrected depth-two lookahead may resolve a one-step near-tie only when all three ensemble members agree; disagreement falls back to the best one-step action.

Progress remains 60%, G4 remains denied, and protected Round 684 remains unopened.
