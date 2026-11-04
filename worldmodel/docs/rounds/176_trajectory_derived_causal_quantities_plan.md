# Round 176 — Trajectory-Derived Causal Quantities Plan

Round 176 removes prepared branch summaries from the trusted input boundary.
For each structured branch trajectory, the system must derive terminal position,
terminal velocity, discounted causal persistence relative to a declared
same-action reference, and maximum expected constraint cost.

For branch \(b\), reference \(r(a_b)\), scales \(s_x,s_v\), and discount
\(\gamma\), persistence is frozen as

\[
P(b)=\frac{\sum_{k=1}^{H}\gamma^{k-1}
\left(\|x_k^b-x_k^r\|/s_x+\|v_k^b-v_k^r\|/s_v\right)}
{\sum_{k=1}^{H}\gamma^{k-1}}.
\]

Risk is \(\max_k p(c_k) I_b\). Calibration and held-out raw trajectories are
separate artifacts. Derived held-out data cannot participate in threshold
selection. All values must be finite and dimensioned in SI units.
