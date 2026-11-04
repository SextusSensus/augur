# Round 105 Plan: Probe–Task Episode Isolation

Date preregistered: 2026-08-09  
Status: causal boundary and gates frozen; no generation, fit, or external audit evaluated

## Single causal change

Round 105 reuses Round 104's twelve histories, 576 groups, 6,912 rows, candidate
programs, physical contexts, contact residual basis, four training candidates,
and every authority threshold. It changes only episode topology.

For each row, initialize the physical context and execute the frozen `fast_push`
calibration probe. Compute the sixteen-coordinate observable mechanism latent.
Then terminate that physical episode. Reinitialize the same context at its
canonical robot/object geometry, settle it, execute the four-step anchor, and
branch the four-step candidate. The task pre-state cannot inherit robot pose,
object pose, velocity, contact, or impulse from the probe episode. Only the
validated latent crosses the reset boundary.

## Preregistered audit

Require exact population counts; twelve unique task pre-state digests per
context; minimum relative-pose span `0.05 m`; minimum object-velocity span
`0.05 m/s`; exact sibling identity; equal depth/progress; a recorded reset for
every generated row; and zero probe-state fields copied into task initialization.

Fit nothing unless coverage passes. If it passes, refit the frozen Round 101
absolute architecture inside whole-friction source folds and select contact
residual ridge `{10,100}` with absolute weight `{0.1,1}` subject to the unchanged
state/mechanism dependence and physical constraints. Open the interpolation
split once after freezing. Passing remains offline planar-simulator authority
only, not closed-loop, safety, hardware, or deployment authority.
