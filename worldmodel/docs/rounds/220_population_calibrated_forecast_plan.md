# Round 220 Plan: Population-Calibrated Contact Forecasting

Use disjoint deterministic populations for three analytical contact families:
low-degree trees, compliant cycles, and near-rigid cycles. Runtime dispatch sees
only CSR signatures; family labels exist solely to construct and audit the test.
All graphs use 16 contacts so the preregistered observable degree partition is
identifiable; an initial pre-evaluation construction mixing 8, 12, and 16 contacts
left the compliant stratum with only 17 calibration cases and failed closed before
any evaluation was run.
The first fixed-size source dispatch also failed closed before evaluation because
the largest-gap rule split inside the broad compliant cluster, leaving one
calibration case. Round 220 therefore preregisters a two-cluster one-dimensional
least-squares split of source coupling signatures; Round 219's default remains
unchanged. No evaluation record selects this repair.
The first formal calibration run also revealed overlapping numeric seed blocks
between a source family and the next role. The namespace is repaired to disjoint
10,000-wide role blocks before any evaluation is opened; role-disjointness is an
explicit gate.

- structural source: 12 graphs/family, used only to fit regime thresholds and a
  one-sided upper support envelope with 100% numerical margin;
- work calibration: 40 new graphs/family, used to fit the empirical `95%` upper
  quantile of actual/raw remaining-work ratio after a fixed 40-sweep pilot;
- untouched evaluation: 60 new graphs/family.

For `n` calibration ratios and miscoverage `alpha=0.05`, use order statistic
`ceil((n+1)(1-alpha))`, capped at the largest observed finite ratio. This cap
makes the nominal conformal statement approximate rather than exact when the
requested rank is `n+1`; report that limitation explicitly. A noncontracting
trace that still requires work has infinite ratio and makes its regime unusable.

On evaluation, require at least 90% signature support in every family, at least
90% empirical forecast coverage among supported cases, and a one-sided exact
95% Clopper-Pearson lower bound of at least 0.80 per dispatched regime. For each
undercovered case, assign a diagnostic budget midway between forecast and actual
work: report the resulting optimistic-decision rate and require its exact 95%
upper bound to be at most 0.20. The downstream budgeted solver must still expose
no state on every such miss. Also require median forecast inflation below 10x in
every regime, deterministic role separation/replay, exact term accounting,
invalid-policy rejection, and nongranting outputs.

The binomial interval describes repeated draws from these analytical generators,
not real robot environments. It does not establish exchangeability outside the
generator, exact conformal coverage, wall-clock deadlines, friction, simulator
transfer, hardware safety, or deployment authority.
