# Round 301: environment-derived safety barriers

## Result

**FAIL — 7/10 sealed gates. Environment-derived barrier promotion is withheld.**

Live nonvisual tracks deterministically produce provenance-linked conservative
linearizations, missed tracks are explicit, frame covariance passes, manual and
derived decisions agree, negative lower-confidence gaps abstain, and all outputs
remain nongranting.

The central failure is representational. The observed relation is a compliant
support contact. Treating its tracked gap as a rigid center-position half-space
causes the CLF-CBF controller to abstain immediately, even though the contact
solver certifies supported motion. Contact gap is an internal complementarity
coordinate and must be checked using the solver's predicted next gap, not only
body-center displacement.

Two additional gates are evaluator defects: reference/static equalities differ
only at `2.17e-18` to `6.94e-18`, and the dynamic test translated along world x
instead of the reconstructed body-frame normal (`2.67e-9` mismatch). These do
not repair the substantive closed-loop failure, so the round remains negative.

The next round must freeze this evidence, expose scenario-specific terminal gap
predictions, and certify nonpenetration directly in tracked contact coordinates.
