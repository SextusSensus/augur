# Round 740: catastrophic-tail diagnosis

Round 740 tested whether rare high-regret decisions are prospectively detectable from
the frozen parent's native uncertainty and structured physical context.

| Role | Catastrophic states | Tail share of total regret | Maximum regret |
|---|---:|---:|---:|
| Selection | 2 / 128 | 99.72% | 1.476320 |
| Calibration | 2 / 128 | 98.44% | 4.342598 |

No prospective score captured every catastrophic state inside the highest-risk 10%
on both roles. Peg–hole proximity captured both selection catastrophes but none of
the calibration catastrophes. Predicted failure probability and information gain
each captured only one of two calibration catastrophes and none on selection.
Ensemble disagreement, selected score variance, top-two margin, and analytic-parent
disagreement captured no catastrophic state in either role.

Selected-action transition error is not prospective because it requires observing
the successor. It was lower than average on selection catastrophes but much higher
on calibration catastrophes, reinforcing that the tail is heterogeneous.

The verified interpretation is **partially detectable tail**. Evidence:
`c283fe1233224a5cbde0c412f81ad2379524e0871b0482c77f515f639294e09b`.

## Required correction

Existing confidence heuristics cannot safely gate the tail. The next model must learn
candidate regret and its upper tail explicitly. That requires broader fit coverage,
tail-balanced examples, asymmetric underestimation penalties, and a distributional
decision score. Fresh selection and calibration must remain disjoint from this new
fit corpus.

Progress remains **60%**. Outer and closed-loop evaluation remain denied.
