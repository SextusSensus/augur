# Round 187 — Label-Free Shift Monitoring Plan

At decision time, compare each regime-score window with its calibration
reference using a two-sample Kolmogorov–Smirnov statistic. Use family-wise
\(\alpha=0.05\) with Bonferroni correction across five regimes and require at
least 200 observations per window. Any rejected regime causes abstention.

The round must also demonstrate the impossibility boundary: a pure concept shift
with unchanged score distribution is invisible to label-free monitoring and must
be caught later by the labeled calibration audit.
