# Round 66: Geometric No-Interaction Invariant

Date: 2026-08-09  
Result: **accepted (10/10 gates passed)**  
Evidence: `data/round-66-geometric-no-interaction-invariant.json`

## Invariant

When x-axis surface gap is positive, object velocity x is nonnegative, and
commanded velocity x is nonpositive, the one-step action cannot cause contact
with or motion of the object. The identity-bound adapter projects predicted
displacement, contact probability/event, and impulse to exact zero.

Sixteen idle/retract trials satisfy the condition. Their oracle maximum absolute
displacement is `5.62e-6 m`, maximum impulse is zero, and none has force contact.
All other predictions—including every approaching action—remain byte-identical
to Round 65. The model is not refit and no objective changes.

## Results

| Metric | Calibration | Unseen friction |
|---|---:|---:|
| Top-action accuracy | 80.00% | 77.78% |
| Mean normalized regret | 0.02548 | 0.01775 |
| Maximum normalized regret | 0.40690 | 0.26112 |
| Pairwise utility accuracy | 95.56% | 94.97% |
| Displacement improvement | 89.84% | 86.94% |
| Impulse improvement | 63.38% | 65.45% |
| Contact balanced accuracy | 100% | 100% |

Relative to Round 65, source top accuracy rises from 60% to 80% and unseen top
accuracy from 66.67% to 77.78%. Every unchanged decision, physical accuracy,
refusal, causal boundary, and reproducibility gate passes.

## Scientific interpretation

The accepted system is explicitly hybrid. Learned regression represents
contingent contact physics; a geometric invariant handles an exact no-effect
region that statistical approximation should not relearn. This prevents tiny
continuous prediction errors from reversing discrete idle-versus-retreat
choices while preserving learned predictions where interaction is possible.

## Accepted claim and boundary

Accepted: one-step target-conditioned action selection from invariant-bound
learned physical outcomes on the matched simulator and unseen friction.

Not accepted: multi-step planning, closed-loop policy execution, other geometry
or embodiments, hardware transfer, safety, or deployment.

## Identities

- contract identity: `2a36680f502e05d6a5304ea5a505a40b368df42d4b51d761d10980f2ba3cc019`;
- contract file SHA-256: `ae6ade0745d5a05425e3ef322e2396f14b692b863aa5d7f6050b773647347945`;
- core audit SHA-256: `be04712669281f75db334d3984d59d86c9d58ac648450b66b0664b0666242305`;
- evidence file SHA-256: `0e54d2e2221f2826a84e44a75a98f17cf8de20f8b0445406fc5dae0a2ee09f47`.

## Next falsifiable step

Extend target-conditioned selection into a receding-horizon task with state
recursion, recomputation after each observed transition, cumulative terminal
and contact costs, and explicit abstention whenever a required outcome leaves
its authority region. Compare against one-step greedy and oracle-search
baselines before claiming planning.
