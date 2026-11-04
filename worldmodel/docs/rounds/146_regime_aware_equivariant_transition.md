# Round 146: Regime-Aware Equivariant Transition Model

Date: 2026-08-09  
Result: **accepted source-regime model; 8/8 gates passed**  
Evidence: `data/round-146-regime-aware-equivariant-transition.json`  
Evidence SHA-256: `21c9e835337ccd0f6e95fe05ee82a4121b10a508cf439950704ea18127e68a64`

Round 146 trains the first model directly on causal transition traces rather
than terminal programs. It uses 97,200 fit transitions and 75,600 disjoint
calibration transitions, with 27 causal state/action/mechanism inputs and five
dimensioned physical outputs. Friction-grouped cross-validation selects 32 RBF
centres, ridge `1e-5`, and bandwidth `9.06977`. The serialized checkpoint is
26,526 bytes at SHA-256
`7e1224df0b5a96a6c0410c11a79afe50c7397d805b6c39f150da1d069d1c753f`.

On calibration anchors, 2D displacement RMSE improves from `0.04858 m` under
constant motion to `0.03117 m`; velocity RMSE improves from `0.29914 m/s` to
`0.18408 m/s`. Contact Brier score is `0.09782` versus `0.18723` for the
fit-prevalence baseline, with precision `0.78033` and recall `0.72844`.

Minimum marginal coordinate coverage is `0.91258` overall and `0.91056` in the
worst solver/cone group; joint five-coordinate coverage is `0.81853`. All
radii remain far inside the frozen physical maxima. The geometric certificate
applies to 92,153 transitions, every one having exact target and predicted zero
impulse. Point predictions, interval sets, contact probability/decisions, and
certificate decisions have exactly zero reflection error on the audit set.

An independent process reproduces core SHA-256
`bf90adf2c122265fffdfb2293b5597c17fb11a16c4185c053284a958e39069f2`.
No calibration target is used for parameter learning, and no reserved off-grid,
future-state input, goal, or controller read occurs.

Accepted authority is limited to one-step source-regime transition prediction
and bounded marginal uncertainty. Off-grid physical transfer, recursive
rollout, planning, control, and hardware deployment remain unproven.

