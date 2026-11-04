# Round 230: Persistent Frictional Contact Chain

Result: **FAIL**, 10/12 gates.

The recursive mechanics pass their substantive intervention and safety gates.
Subcritical force sticks and transmits through every contact; supercritical force
slips at the saturated upper interface; zero friction recovers free acceleration;
upward intervention opens only the upper gap. A 200-step loaded stick rollout
remains constrained with maximum residual `9.09e-11`. Discrete momentum error is
`5.56e-17`; one-second slip velocity agrees across three timesteps within
`7.42e-14`; reflection, replay, invalid-state, no-state exhaustion, and nongranting
gates pass.

The two static numerical gates fail: maximum weight-above impulse error is
`1.925e-9` versus `2e-10`, and maximum nominally static velocity/error is
`3.224e-10` versus `2e-10`. These arise while solving contacts to default
fixed-point tolerance `1e-10`; the long-horizon system remains stable, but the
requested static authority is stricter than the chosen solve precision.

The result motivates adaptive precision certification rather than weakening the
invariants. Persistent dynamics are not accepted at the strict static threshold
until refinement demonstrates state convergence. Arbitrary graphs, sensing,
3D friction, learned forces, control, simulator parity, hardware, and deployment
remain unresolved.
