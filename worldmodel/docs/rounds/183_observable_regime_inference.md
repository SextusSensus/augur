# Round 183 — Observable Regime Inference

A calibration-only threshold classifier now routes contact, non-contact,
low-speed, high-speed, and near-boundary states using only observable physical
features. All five held-out routes are recovered. Feature uncertainty crossing
any threshold causes abstention, and outcome or residual inputs are refused.

The observables and labels remain analytical, and the classifier is a compact
threshold rule rather than a learned nonlinear representation.
