# Round 148: Recursive Off-Grid Rollout Audit

Date: 2026-08-09  
Result: **rejected; 6/9 gates passed**  
Evidence: `data/round-148-recursive-off-grid-rollout-audit.json`  
Evidence SHA-256: `68fd1ae3e8271b17eef931575d905bb64018825e16d64de59a2e40c88c2f9d61`

Round 148 removes teacher forcing from all 6,480 reproduced off-grid programs.
After initialization, the recursive path reads zero recorded states or contacts:
it integrates known robot commands and feeds predicted object state, contact,
and impulse into the next transition. A fresh process reproduces the complete
core digest `a4929ee7090750809eb3bf5fc23c68db911900006999a26fdaa8c170778800e2`.

Recursive displacement remains better than constant motion at all audited
horizons, but error compounds beyond the frozen terminal bound. Displacement
RMSE grows from `0.06922 m` at horizon 1 to `0.20533`, `0.24371`, and
`0.31189 m` at horizons 3, 5, and 10; the terminal limit is `0.25 m`. The worst
terminal group reaches `0.33969 m` at cone-off friction `0.2275`.

Velocity fails the all-horizon baseline gate: model/baseline RMSE is
`0.39997/0.39069 m/s` at horizon 3, `0.21035/0.17834` at horizon 5, and
`0.15663/0.09750` at horizon 10. Contact history is the clearest instability:
Brier rises to `0.36552` at horizon 3 and `0.25787` at horizon 5, versus frozen
prevalence baselines `0.20751/0.13884`; it remains slightly worse at horizon 10.

Teacher-forced step error stays much lower at later horizons, localizing the
failure to self-conditioned state/contact distribution shift rather than basic
one-step inference. Physical workspace and speed limits remain satisfied, and
recursive state, contact, certificate, and impulse reflection errors are exactly
zero. One-step source and off-grid authority from Rounds 146–147 remains valid;
ten-step recursive authority is rejected.

