# Round 175 — Held-Out Causal Abstraction Calibration Plan

## Question

Can abstraction thresholds be selected on calibration tasks, frozen, and then
compress held-out futures without changing the best action or merging a
safety-critical outcome into an ordinary class?

## Selection rule

For policy \(\theta\), maximize branch compression on calibration tasks subject
to

\[
\max_i \operatorname{regret}_i(\theta) \le 0.01,
\qquad M_{hazard}(\theta)=0.
\]

Regret is evaluated against the complete branch distribution. A branch whose
risk exceeds the frozen safety threshold must remain a singleton. The held-out
file is not an input to calibration and its hash is absent from the policy.

Passing this analytical experiment will establish leakage-safe threshold
selection mechanics, not real-world threshold validity.
