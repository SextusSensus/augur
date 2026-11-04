# Round 126: Passive-Decay Transition

Date: 2026-08-09  
Result: **accepted; 8/8 gates passed**  
Evidence: `data/round-126-passive-decay-transition.json`

Round 126 selected `lambda = 1.0 s^-1` from six source-only candidates. Every
candidate satisfied the frozen all-program source constraints; the selected
rate reduced worst-depth source idle physical error from the zero-rate control's
`0.15865` to `0.10917`. Active-action predictions remained exactly identical to
Round 120.

| Partition | Depth 4 physical/regret/rho | Depth 8 physical/regret/rho | Depth 10 physical/regret/rho |
|---|---|---|---|
| Source | 0.23577 / 0.09729 / 0.69110 | 0.29326 / 0.09084 / 0.63768 | 0.34252 / 0.09281 / 0.53936 |
| Held-out friction | 0.20313 / 0.06207 / 0.74582 | 0.23628 / 0.07474 / 0.66644 | 0.29963 / 0.08839 / 0.53856 |
| Held-out velocity | 0.24820 / 0.10683 / 0.68228 | 0.31657 / 0.11069 / 0.64240 | 0.37620 / 0.10773 / 0.54717 |
| Joint held-out | 0.21754 / 0.07975 / 0.74908 | 0.26765 / 0.09954 / 0.65831 | 0.35017 / 0.10031 / 0.52239 |

All physical errors remain below `0.50`, regrets below `0.15`, and external
Spearman correlations above `0.40`. This accepts bounded passive-decay closed
prediction and ranking for the frozen simulator slice. It does not establish
realized controller, hardware, perception, or deployment authority. The next
round may reopen the exact Round 121 controller audit with this checkpoint and
no controller-setting change before source feasibility is evaluated.
