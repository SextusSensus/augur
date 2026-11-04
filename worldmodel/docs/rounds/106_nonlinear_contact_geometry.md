# Round 106: Nonlinear Contact Geometry

Date: 2026-08-09  
Result: **not accepted (9/13 gates)**  
Evidence: `data/round-106-nonlinear-contact-geometry.json`

Round 106 evaluates twelve preregistered radial, contact-hinge, and bounded
time-to-contact residual models on the unchanged reset-isolated population.
Dataset identity, coverage, episode isolation, physical bounds, integrability,
lineage, and independent reproduction all pass.

The diagnostic winner is `contact_time`, ridge `10`, absolute weight `1`. It
achieves source/untouched physical error `0.18697/0.16371`, normalized regret
`0.08520/0.08371`, and Spearman rho `0.32491/0.34558`. This is the strongest
full-order correlation in the same-depth branch, but untouched rho remains below
the frozen `0.40` gate.

State ablation worsens pair error by `6.21%`, up from `0.25%` in Round 105 but
below `10%`. Mechanism ablation worsens it by only `2.42%`. The model interacts
mechanism coordinates with action/contact summaries, but not jointly with the
current gap and radial/tangential velocity that determine whether the same
mechanism produces contact, slip, or separation.

No nonlinear contact-geometry authority is accepted. The next model should add
a small preregistered set of mechanism–state–action terms rather than a generic
higher-order expansion.

Evidence SHA-256:
`16c195b980befd06ce645c8b8eb884af2eff1838744713068a17a6df8caa6241`.
