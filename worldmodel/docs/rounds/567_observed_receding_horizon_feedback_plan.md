# Round 567 observed receding-horizon feedback: plan

Status: preregistered  
Target ABI: v230

## Product gap

ABI v229 proposes a goal-conditioned action but does not prove that the action was
attempted, observe a later world, measure realized goal progress, or decide whether
to replan. Treating a proposal or prediction as execution evidence would corrupt the
physical reasoning loop.

## Required composition

ABI v230 will bind:

1. the exact prior ABI v227 memory certificate;
2. the exact ABI v229 goal-conditioned proposal rooted in that memory;
3. the unchanged physical goal specification;
4. explicit measured, simulated, or virtual action-outcome evidence; and
5. a later accepted ABI v227 memory certificate containing a newly observed target.

## Progress mathematics

The same weighted interval distance used by ABI v229 is reconstructed from the prior
and later observed target state. If these are \(D_b\) and \(D_a\), the realized
progress interval is

\[
\Delta D=[D_b^{lower}-D_a^{upper},\;
          D_b^{nominal}-D_a^{nominal},\;
          D_b^{upper}-D_a^{lower}].
\]

The conservative decision uses upper terminal distance:

- `goal_reached` when \(D_a^{upper}\) is within goal tolerance;
- `progress_replan` when upper distance improves by at least the declared threshold;
- `no_progress_replan` when change is smaller than the threshold;
- `diverged_replan` when upper distance increases;
- `abstained` when action attempt/measurement/completion or fresh target observation
  is absent.

## Required invariants

- Prior proposal, prior memory, goal, selected action, observed action, and later
  memory are byte-identity bound.
- Memory ticks, action interval, clock, embodiment, action space, and frame agree.
- The later target must be actively observed at the later memory tick; a persisted or
  predicted target cannot stand in for feedback.
- The action schema must match the proposed action, while measured values may differ.
- Inputs remain immutable; repetition is deterministic; failure is atomic.

## Explicit non-claims

Reported action evidence does not by itself prove producer authenticity, physical
execution, causal attribution, controller stability, closed-loop convergence, task
success beyond the declared tolerance test, collision freedom, safety, hardware
approval, deployment, runtime authority, policy authority, or execution authority.

