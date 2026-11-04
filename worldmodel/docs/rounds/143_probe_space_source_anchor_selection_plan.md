# Round 143 Plan: Probe-Space Source-Anchor Selection

Date: 2026-08-09  
Status: preregistered before implementation

## Question

Can deterministic source anchors selected in observable intervention-response
space cover the low-friction physical regimes more faithfully than uniformly
spaced scalar-friction anchors?

## Frozen inputs and representation

- Use only the 126 source-side probe cases sealed in Round 142.
- Keep cone friction `{off,on}` as separate strata; iteration count must remain
  an invariance check and cannot create additional anchors.
- For each friction and cone stratum, concatenate the 16-dimensional mechanism
  fingerprint with the five dimensioned probe outcomes: object displacement,
  object velocity, and normal impulse.
- Standardize each coordinate using medians and nonzero interquartile ranges
  computed from this Round 142 source grid only. Record every constant or
  clipped coordinate explicitly.
- Do not read rollout-program outcomes, uncertainty residuals, goals, actions
  other than the fixed identification probe, or future validation targets.

## Deterministic anchor procedure

Within each cone stratum, begin with the two endpoint frictions and apply
farthest-first traversal in standardized probe space. Add the lowest-friction
candidate on exact distance ties. Stop at the smallest anchor set whose maximum
nearest-anchor distance is at most `1.0`, or report that the threshold requires
the full grid. Compare the resulting covering radius with an equal-cardinality
uniform-friction baseline. Anchor selection must be identical across the three
iteration settings.

## Frozen diagnostic gates

- all 126 Round 142 cases are consumed without mutation;
- standardized coordinates and distances are finite and reproducible;
- anchor identities are exactly iteration-invariant within each cone stratum;
- farthest-first trace, tie handling, covering radius, and baseline comparison
  are retained in evidence;
- no rollout target, residual, future validation, controller, or goal reads;
- upstream Round 142 evidence remains byte-identical.

Passing this round authorizes only a source-acquisition design. It does not
authorize a trained predictor or uncertainty interval. A later round must
materialize full rollout populations at the selected anchors and evaluate a
frozen model on newly sealed friction values that were never candidates in this
selection procedure.

