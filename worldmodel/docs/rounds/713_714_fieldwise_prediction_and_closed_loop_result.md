# Rounds 713–714 fieldwise prediction and closed-loop result

Round 713 separates non-quaternion and quaternion fallback decisions. Three gates trained on the six Round 711 development domains and were evaluated once on three new, model-unopened domains containing 6,912 counterfactual action pairs.

All three new domains passed all five prediction gates independently. In aggregate, masked terminal-state MAE improved from 0.019330 to 0.013534, terminal utility error from 0.211388 to 0.187717, and quaternion error from 0.001554 to 0.001531. Pick and Push improved all three metrics; Peg improved state and quaternion metrics. Independent verification passed 15 of 15 checks (`7661b576783b43f30bbaee624e4d328f15e0fbf358e4cc7a6173bae437d64b05`).

Round 714 integrated that correction into a depth-two planner that selected the first action whose best predicted second-step outcome had maximum corrected utility. Runtime and causal integrity passed 10 of 10 checks, including permutation invariance, pre-outcome decision freeze, post-freeze counterfactual access, exact replay, artifact identity, and firewall checks.

Decision quality failed. Epsilon-optimal rate was 0.8298, pooled advantage was -0.0217, and mean regret was 0.4158. Peg was the dominant failure with 0.6667 epsilon-optimal decisions, -0.1506 mean advantage, and 1.1859 mean regret. Only five of ten G4 gates passed (`b5d5393702d274d4b4108e1202d08583aa8ee79764e89a41cb95f8a38daaee71`).

This proves that better multistep state prediction is not sufficient for better decisions when the planner maximizes recursively predicted terminal utility over 64 branches. Maximization exposes the policy to extreme ranking errors. The next controller must preserve the strong immediate-action ranking and use multistep reasoning conservatively, as a tie-break rather than an unrestricted override.

Verified research-to-product progress remains 60%. G4 is not earned, protected Round 684 remains unopened, and no hardware or visual generation was used.
