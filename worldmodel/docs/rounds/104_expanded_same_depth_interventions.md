# Round 104: Expanded Same-Depth Interventions

Date: 2026-08-09  
Result: **not accepted (8/12 gates)**  
Evidence: `data/round-104-expanded-same-depth-interventions.json`

Round 104 expands the exact intervention population from four to twelve
equal-depth histories per physical context. It produces the preregistered 576
groups, 6,912 rows, 360 source groups, and 23,760 source sibling pairs. Sibling
pre-state identity, equal depth, progress, antisymmetry, cycle closure, lineage,
and reproducibility all pass.

Independent-state coverage fails. Contexts contain only 10–12 distinct digests,
not twelve uniformly, and minimum object-velocity span is exactly `0 m/s` even
though relative-pose span exceeds `1.22 m`. The fast mechanism-identification
probe runs in the same episode before the anchor history; it frequently moves
the pusher beyond the object. Several histories then vary free-space pusher pose
without exciting object dynamics.

No candidate satisfies both dependence gates. The diagnostic ridge/absolute
weight is `10/0.1`. Mechanism ablation worsens pair error by `6.77%`, closer to
the required `10%`, while removing state improves it by `3.62%`. Source and
untouched regret are strong at `0.08504/0.07128`, but untouched Spearman rho is
only `0.14107`. Source/untouched physical error is `0.37853/0.14506`.

No expanded-state authority is accepted. The next dataset must run mechanism
identification in an independent episode, preserve its observable latent, reset
the physical scene, and only then execute equal-depth anchor interventions.

Evidence SHA-256:
`933cea557bf3594f2848f063a058b7e4c530a9bc2bb6af2247a6d433e097bccf`.
