# Round 218: Condition-Supported Forecasting

Result: **FAIL**, 10/13 gates.

The observable CSR support envelope behaved as intended: all six source graphs
were contained, while a 15-degree shared-contact graph and a matrix with diagonal
spread `2549.0` were refused before pilot work with no contact state. However,
the forecast did not transfer usefully inside that envelope.

A low-compliance 32-contact source grid required `8,919` sweeps after its fixed
pilot predicted `244`. Covering this miss forced the global remaining-work safety
factor to `43.70045`. That factor was safe on source graphs but overly conservative:
the supported easy held-out case and larger-budget held-out recovery were both
refused, so the accepted-residual gate was undefined.

This rejects the hypothesis that a single axis-aligned matrix-support box plus a
single global contraction multiplier provides useful deadline forecasting across
tree and cyclic contact regimes. Observable support detection remains a valid
mechanism result, but forecast calibration must be conditional on convergence
regime and must address late residual plateaus. No runtime, hardware, or deployment
authority is granted.
