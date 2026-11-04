# Round 104 Plan: Expanded Same-Depth Interventions

Date preregistered: 2026-08-09  
Status: intervention population and gates frozen; no generation, fit, or external audit evaluated

## Experimental change

Round 103's 7,920 source pairs derive from only 120 independent source anchor
states. Round 104 changes data coverage, not the representation. It freezes the
Round 103 `contact` basis and expands each physical context from four to twelve
distinct four-action histories: idle, constant cautious/steady/fast push,
constant retract, constant left/right arc, two alternating lateral orders, two
push/retract orders, and a mixed-speed ramp.

Each anchor is initialized and replayed independently. The unchanged twelve
candidate programs branch for four steps from the resulting state. Siblings
must share exactly one canonical pre-state digest. Every context must contain
twelve distinct digests, relative-pose span of at least `0.05 m`, and object-
velocity span of at least `0.05 m/s`. All histories have depth four and progress
`0.4`; neither depth nor progress can identify the anchor.

The simulator workspace guard is set to a nonbinding `4 m` half-extent because
the expanded fast histories can reach the earlier `2 m` fixture boundary. This
guard change does not alter forces, geometry, actions, durations, or targets.

Expected exact population: 576 matched groups and 6,912 rows, comprising 360
source groups/4,320 rows/23,760 sibling pairs and 216 untouched groups/2,592
rows. Pair count is reported separately from independent anchor count.

## Training and authority

Refit the frozen Round 101 quantity-specific absolute architecture inside each
whole-friction source fold because the state distribution has expanded. Fit the
integrable contact residual using ridge `{10,100}` and absolute-consistency
weight `{0.1,1}`. Select four candidates subject to source physical error at
most `0.50` and at least `10%` state and mechanism pair-error degradation.

Preserve exact antisymmetry, cycle closure, immutable lineage, source-only
selection, untouched physical/regret/Spearman gates, refusal behavior, and
independent-process reproducibility. Passing remains limited to offline matched
four-step simulation; it does not authorize closed-loop or hardware use.
