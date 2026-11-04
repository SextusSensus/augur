# Round 138: Bounded Nonlinear Conditional Uncertainty

Date: 2026-08-09  
Result: **rejected; 7/8 gates passed**  
Evidence: `data/round-138-bounded-nonlinear-conditional-uncertainty.json`

Round 138 fits bounded radial-basis conditional absolute-residual quantiles on
6,480 source-fit rows, selects 16 centers and `alpha=0.001` by three-fold
source-only validation, and applies an additive conformal correction on 4,320
disjoint source rows. The unchanged 27 invariant features preserve exact
feature, point, and interval-set reflection with error `0.0`.

The model repairs Round 137's vacuous tails. All transfer radii remain within
the frozen `[2,2,3,3,5]` physical limits, source-calibration minimum coverage is
`0.90625`, lineage is immutable, and independent fitting/reproduction matches
exactly. The complete 17,280-row simulator population is now materialized as a
hashed training artifact, separating expensive physical data collection from
repeatable model training.

Sealed interval authority is nevertheless rejected. Pooled minimum coverage is
`0.85370` and worst-solver minimum coverage is `0.73333`. Friction `0.20` falls
to `0.62778`, while `0.65` and `0.95` reach `0.99028` and `0.94306`.

Distance from source support localizes the failure. Each of the nearest six
support-distance deciles reaches at least `0.93056` minimum coverage, but the
farthest two reach only `0.74537` and `0.33796`. The farthest decile is not
merely uncertain; the model assigns it especially small impulse radii. Round
139 must therefore test a source-calibrated selective authority boundary that
fails closed outside support. It must report both retained coverage and
abstention, rather than claiming calibrated intervals over unsupported states.

