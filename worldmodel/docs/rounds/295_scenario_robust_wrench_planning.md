# Round 295: scenario-robust wrench planning

## Result

**FAIL — 9/10 sealed gates. Robust planner promotion is withheld.**

Full-width horizon-four planning retains all 81 sequences, simulates 120 shared
edges and 240 scenario edges, and certifies both low/high-mass terminal worlds
for every retained plan.

The robust plan is `strong, moderate, zero, zero`; nominal planning selects
`strong, moderate, moderate, zero`. Robust worst-case score is `0.14140` versus
`0.21672` when the nominal sequence is evaluated under uncertainty.

The sole failed gate hard-coded the narrow-beam probe sequence
`strong, moderate, zero, moderate`. Full enumeration found the still-better
final coast. The meaningful requirements—different nominal/robust policies and
lower worst-case cost—both pass, but the exact-sequence conjunction makes the
round negative.

All order, frame (`4.88e-15`), replay, isolation, complexity, shared failure
pruning, and nongranting gates pass. A source-frozen replay must remove only the
invalid exact-sequence expectation.
