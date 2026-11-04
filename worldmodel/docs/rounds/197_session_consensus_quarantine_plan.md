# Round 197 - Session-Consensus Quarantine Plan

## Corrective objective

Round 196 found 5% empirical breakdown. The corrective selector may quarantine
at most one source session, using no target data.

## Frozen reference

The clean Round 194 selection is a content-identified reference. A candidate
selection agrees with it only when the connected-component count is identical
and every coordinate scale, connectivity radius, and support radius differs by
at most 25% relatively.

Because a `k`-neighbor radius changes mechanically when one quarter of the
sample is removed, compare support radii at the reference sample size. In four
context dimensions,

`r_reference_equivalent = r_retained (n_retained / n_reference)^(1/4)`.

The raw retained-sample radius remains the operational radius used for density
coverage; the correction is used only for reference-agreement and breakdown
comparison. Both values must be recorded.

## Consensus rule

1. Attempt the full current-source selection.
2. Independently rerun selection after excluding each session.
3. If the full result agrees with the frozen reference, retain all sessions.
4. Otherwise, quarantine a session only when its exclusion is the unique
   reference-agreeing candidate.
5. Zero or multiple agreeing exclusions are ambiguous and fail closed.

The selected artifact records every attempt, retained-source identity, and any
quarantine. It cannot quarantine more than one session or silently discard
individual records.

## Falsification

Rerun location-shift and bridge-injection contamination at 5%, 10%, and 25% in
each session placement. Use the Round 196 breakdown definition: selection
failure, topology change, or parameter movement above 25%. Compare the robust
curve directly with the recorded 5% baseline breakdown.

## Boundary

The frozen reference is assumed clean and representative. Consensus cannot
handle two corrupted sessions, reference corruption, novel legitimate regimes,
or faults that mimic the reference. Quarantine provides analytical filtering,
not activation or physical authority.
