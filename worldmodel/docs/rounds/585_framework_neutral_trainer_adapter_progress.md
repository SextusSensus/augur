# Round 585 framework-neutral trainer adapter: sealed progress

Status: sealed on 2026-08-17

Both supported jobs now compile into deterministic, framework-neutral trainer
contracts. Learned spec `6876141003271088` defines direct next-state/contact heads.
Hybrid spec `0dc4e21718e48c3d` defines bounded residual and log-scale heads composed with
the content-addressed equation
`f_analytic(s,a)=[s0+a0*dt,s1+a1*dt,s2,s3]`. Hybrid compilation fails without that
exact provider; learned compilation rejects it as an unused dependency.

The contracts close tensor shapes, role routing, loss equations and weights, AdamW
hyperparameters, gradient/nonfinite policy, train-only shuffling, seeds, early
stopping, calibration/test boundaries, resources, and a non-executable exact-resume
checkpoint schema. Relocated inputs reproduce identical artifacts. Nine refusal
controls and artifact tampering fail closed.

No framework was imported, no optimizer step ran, and no weights or metrics exist.
Score change: scientific direction 85% -> 87% (+0.10 weighted), verification 82% ->
83% (+0.07), no-code pipeline 82% -> 88% (+0.18), and product onboarding 52% -> 56%
(+0.08). Overall moves from 55.40% to **55.83%** (public shorthand 56%). Actual
training remains 2%.

Passing proves executable mathematics have been specified, not implemented by a
framework or trained, evaluated, calibrated, exported, or deployed.
