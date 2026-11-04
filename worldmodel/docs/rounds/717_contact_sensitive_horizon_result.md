# Round 717: contact-sensitive planning horizon result

Round 717 is a verified development rejection. Research-to-product progress remains
**60%**, G4 remains pending, and the protected Round 684 acceptance seeds remain
unopened.

The preregistered controller used the Round 716 consensus-anchored depth-two rule for
PickCube and PushCube, but used the Round 695/696 one-step physical ranking for
contact-discontinuous PegInsertion. It evaluated 36 fresh episodes and 265 online
decisions under exact decide-execute-observe-update ordering.

Integrity passed 10 of 10 independent checks. The candidate passed nine of ten G4
gates: epsilon-optimal rate was `0.950943`, pooled mean true advantage was `0.112099`,
pooled mean regret was `0.024491`, every task had positive mean advantage, all 36
episodes selected multiple actions, and all finite-value, causal-freeze, permutation,
and replay checks passed.

The single composite failure was the unchanged per-task regret gate of at most
`0.005`:

| Task | Mean regret | Mean true advantage | Epsilon-optimal rate |
|---|---:|---:|---:|
| PickCube-v1 | 0.010960 | 0.035546 | 0.958333 |
| PushCube-v1 | 0.003431 | 0.110743 | 0.931507 |
| PegInsertionSide-v1 | 0.054038 | 0.189683 | 0.958333 |

The change reduced Peg regret from Round 716's `0.082012` to `0.054038`, but did not
reach the release threshold. Tail analysis shows that regret is concentrated in a
small number of rare decisions rather than spread across ordinary decisions. This
rejects task horizon alone as a sufficient repair and motivates a decision-layer
robust statistic that is less sensitive to one falsely optimistic ensemble member.
Round 717 outcomes are analysis-only and may not choose a numeric coefficient or
threshold for the next candidate.

Independent evidence ID:
`fbed2f9b33105578970885e27185e93f58a1f0595017f20c23e723107dad21f199`.

