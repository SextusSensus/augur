# Round 129: Reflection-Equivariance Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 7/7 gates passed**  
Evidence: `data/round-129-reflection-equivariance-audit.json`

Round 129 separates lateral reflection across the action map, program library,
objective, physical model, simulator substrate, ranking, and realized-record
coverage.

- The seven-action map is exactly closed under `left_arc <-> right_arc`.
- The objective is exactly symmetric: maximum numerical error `0.0`.
- The 12-program library is only `75%` closed. Exact mirrors are missing for
  `alternating_arcs`, `contact_search`, and `mixed_control`.
- Four-step simulator reflection RMSE is `0.03027`.
- Ten-step model reflection RMSE is `0.10782`, with composed objective-cost MAE
  `0.70509`.
- Selection reflection succeeds in `42.31%` of cases where the selected old
  program has a library mirror.
- Round 127 contains 540 source and 324 friction-only true reflection pairs,
  but zero velocity-only or joint pairs because only positive held-out lateral
  velocity was collected.

This accepts exact localization, not symmetry authority. Program closure is the
first necessary repair; model equivariance and mirrored velocity coverage remain.
