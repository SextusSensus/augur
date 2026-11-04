# Round 116: Teacher-Forced Versus Closed Error Audit

Date: 2026-08-09  
Result: **accepted diagnostic; 9/9 gates passed**  
Diagnosis: **shared horizon representation failure**  
Evidence: `data/round-116-teacher-forced-closed-error-audit.json`

Round 116 generated 4,608 complete ten-action trajectories and recorded true
boundaries at actions 4, 8, and 10. No training, fitting, selection, or controller
execution occurred. Teacher-forced and closed predictions used the same initial
condition, actions, latent, checkpoint, and terminal truth. All velocity
initializations were acknowledged before physics, and a fresh process reproduced
the complete trajectory and metric digest.

Source results:

| Depth | Teacher physical | Closed physical | Teacher regret | Closed regret |
|---:|---:|---:|---:|---:|
| 4 | 0.22151 | 0.22151 | 0.08729 | 0.08729 |
| 8 | 5.73984 | 4.62570 | 0.29374 | 0.29455 |
| 10 | 7.09023 | 140.91692 | 0.36319 | 0.34974 |

Joint held-out velocity/friction results:

| Depth | Teacher physical | Closed physical | Teacher regret | Closed regret |
|---:|---:|---:|---:|---:|
| 4 | 0.19763 | 0.19763 | 0.07403 | 0.07403 |
| 8 | 4.73941 | 4.58226 | 0.29387 | 0.28851 |
| 10 | 2.97726 | 140.62414 | 0.35922 | 0.36008 |

Depth-4 predictions are exactly identical between modes. Teacher-forced
depth-10 physical error is `32.01x` depth-4 error on source and `15.06x` on the
joint held-out partition, far beyond the frozen `1.5x` stability limit. Closed
depth-10 error is additionally `19.87x/47.23x` its teacher-forced counterpart.

Therefore self-fed drift is real but not the first failure: even true
intermediate states do not repair later-chunk prediction. The model was trained
only on depth-zero four-action branches. Later chunks contain different action
positions, state distributions, contact histories, and a final two-action
horizon. Closed-state training alone cannot establish recursive authority.

## Next falsifiable step

Build a depth-balanced transition dataset at program depths 0, 4, and 8. Every
row must include observed intermediate geometry, velocity, normalized program
progress, the next chunk padded to the fixed action schema, chunk length, and
the same mechanism latent. Train one shared phase-aware physical transition
model using source frictions and source velocities only. Hold out complete
friction, velocity, and joint partitions. First require teacher-forced physical
and ranking authority at every depth; only then reopen closed recursion.
