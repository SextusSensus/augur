# Round 187 — Label-Free Shift Monitoring

A Bonferroni-controlled two-sample KS monitor now audits all five regime-score
streams before labels arrive. Benign score shift reports; a harmful covariate
shift abstains across all regimes. A pure concept shift with identical score
distribution is intentionally shown to be invisible online and is caught only
when delayed labels enable the calibration audit.

This impossibility boundary prevents label-free monitoring from being described
as a universal concept-shift detector.
