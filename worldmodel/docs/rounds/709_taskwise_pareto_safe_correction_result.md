# Round 709 task-wise Pareto-safe correction result

Round 709 tested whether a mathematically transparent, task-conditioned correction could preserve the useful multistep residual while avoiding the task-specific failures of learned gates. The candidate was calibrated entirely from fold-held-out training predictions; prior evaluation data and protected Round 684 seeds were not accessed.

For each task, a frozen 21 by 21 grid searched non-quaternion and quaternion correction strengths. Selection maximized the minimum relative improvement across masked state MAE, terminal utility error, and quaternion error. All three tasks improved all three metrics on 2,808 out-of-fold training sequences. Calibration verification passed 14 of 14 checks (`0abcef44a6148e2d66840feab9b4c45401c841b8a406637b9327d3398f4a5ffc`).

Fresh evaluation used 36 new episodes, 288 states, and 252 adjacent two-step sequences with exact reset and branch replay. The candidate improved overall state MAE from 0.021634 to 0.019410, but utility error worsened from 0.321242 to 0.331934 and quaternion error worsened from 0.003058 to 0.003202. Pick and Push each improved two of three metrics. Peg improved only state MAE; its utility and orientation errors worsened. Two of five gates passed, so Round 710 closed-loop evaluation is forbidden. Independent verification passed 15 of 15 checks (`4bee43cc9824583c3e07254bba5872a63db4d2360f4c7590852934c4adbe6655`).

This rejects static task identity as a sufficient correction selector. The same task contains physically different regimes in which a residual can help or harm. The next development step must collect broader training-only physical regimes and learn a state-conditioned safety decision under nested domain holdouts. Selection must demonstrate task-wise safety on entire held-out collection domains, not only on randomly mixed folds. Evaluation records from Rounds 703, 705, 707, and 709 remain forbidden for training and model selection.

Verified research-to-product progress remains 60%. The protected Round 684 seeds remain unopened and no hardware was dispatched.
