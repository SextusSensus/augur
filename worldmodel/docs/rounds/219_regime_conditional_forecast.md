# Round 219: Regime-Conditional Contact Forecasting

Result: **PASS**, 12/12 gates.

Source-only signature gaps produce a degree threshold of `5.0` and normalized-
coupling threshold `2.992863`. Without runtime topology labels, they dispatch
graphs into low-degree, compliant-cycle, and near-rigid-cycle regimes. Separate
remaining-work factors are `1.29643`, `1.0`, and `8.70388`, respectively.

The easy held-out low-degree case converges in `10,560/100,000` sparse terms.
The near-rigid held-out case refuses a `20,000`-term deadline after its `3,480`-
term pilot, with no impulses or dual state, then converges under a separate
ten-million-term ceiling after `38,976` terms. A high-degree unsupported graph
is rejected before pilot work. Maximum accepted constraint residual is
`1.18e-10`; dispatch and replay are deterministic and nongranting.

This repairs the specific global-factor failure from Round 218 on small analytical
families. One compliant-cycle source record supports that regime, thresholds are
empirical, and no theorem guarantees homogeneous convergence inside a regime.
Calibrated probabilities, friction, elapsed-time latency, simulator transfer,
hardware, and deployment authority remain unestablished.
