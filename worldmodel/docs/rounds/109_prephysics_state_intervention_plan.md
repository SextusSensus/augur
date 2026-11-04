# Round 109 Plan: Pre-Physics State Intervention

Date preregistered: 2026-08-09  
Status: single protocol change and gates frozen; no generation, fit, or external audit evaluated

Round 109 reuses every Round 108 component: isolated friction probe, twelve
surface-gap/lateral-offset states, eight friction mechanisms, twelve candidate
programs, four-step horizon, contact-time model, four ridge/consistency
candidates, analytic objectives, and authority thresholds.

It removes exactly one operation: task settling. Immediately after `init`, the
canonical task pre-state is the commanded robot pose, object pose `[0,0]`, and
object velocity `[0,0]`. No simulator `step` may occur between task initialization
and the first candidate action. The pre-state digest is computed from that
canonical specification. Each grid cell must therefore have exactly one digest
across all eight mechanisms, and a physics-step counter audit must report zero
pre-branch substeps for all 1,152 rows.

The probe episode remains independently settled and executed before the task
reset; only its observable latent crosses the boundary. Expected population and
all source/external splits remain exactly Round 108.

Selection and passing gates are unchanged. Passing would authorize only the
zero-initial-velocity, pre-physics controlled-state, offline four-step planar
slice. Dynamic initial-state crossing, closed-loop control, safety, hardware,
and deployment remain unproven.
