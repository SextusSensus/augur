# Round 196 - Source-Session Contamination Breakdown

The analytical Gauntlet reruns the complete topology selector after deterministic
location-shift and bridge-injection contamination is placed into each source
session at increasing fractions. Selection failure, topology change, or any
parameter shift above 25% counts as breakdown.

The report exposes empirical breakdown fractions and complete influence curves;
it does not require the existing selector to appear robust. Nominal data must
reproduce exactly, and every selector failure is counted rather than discarded.
No target query or label is read.

These two analytical contamination families do not cover arbitrary sensor
faults or adversaries. The audit diagnoses fragility and grants no authority.
