# Rounds 722–723: forced liveness rejection and gate correction

Rounds 722 and 723 independently reject forced action novelty as a safe solution to
the original episode-diversity gate.

Round 722 applied repeated anti-stiction pulses whenever the Peg controller selected
the previous action. It achieved action diversity in all 36 episodes, but Peg mean
regret rose to `0.119896`. Independent integrity passed 10 of 10 and development
passed nine of ten gates; evidence is
`1cb29b3311a17933b9dd3729323f694a5ea519d55815ee74bed8f383992decdd`.

Round 723 added an immutable decision index to the request contract and allowed only
one pulse at the first post-initial decision. It again achieved 36/36 action diversity,
but fresh-state regret rose to `0.022625/0.005812/0.047023` for Pick/Push/Peg and
pooled epsilon-optimal rate fell below 0.95. Independent integrity passed 10 of 10;
evidence is `d09de03fe06cf07ed80c93c409bea624dbf702a45c121541d5602efce2b32a5c`.

These failures establish a semantic defect in the original liveness gate. Round 721's
four constant-action episodes had zero selected oracle regret: persistence was an
optimal physical decision, not policy collapse. Requiring every episode to change a
command incentivizes harmful exploration and conflicts with the project's primary
objective of correct physical decisions.

Round 724 therefore versions the gate prospectively. Every episode must either use
multiple physical actions or have every selected decision within the unchanged
`0.005` epsilon-optimal regret band. In addition, every task must exhibit at least two
distinct selected actions across the full campaign. All other quality, causal,
numerical, permutation, replay, and firewall gates remain unchanged. The unmodified
Round 721 planner must pass this rule on new seeds; Round 721–723 outcomes cannot
satisfy it retroactively.

Progress remains **60%**, G4 remains pending, and Round 684 remains unopened.

