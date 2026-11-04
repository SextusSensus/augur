# Round 567 observed receding-horizon feedback: progress

Status: sealed  
ABI: v230

## Result

ABI v230 closes an observation-feedback boundary across prior persistent memory,
the exact ABI v229 selected action proposal, explicit measured/simulated/virtual
action-outcome evidence, and a later persistent-memory observation. It reconstructs
before/after goal-distance intervals and emits one of five explicit decisions:

- goal reached within conservative tolerance;
- observed progress, replan;
- insufficient observed progress, replan;
- observed divergence, replan; or
- abstain because action or fresh target observation is missing.

The certificate reports temporal association and producer claims. It intentionally
does not promote those claims to authenticated physical execution or causal
attribution.

## Verified behavior

- Moving a target from 0 m to 4 m toward a 10 m goal reports 4 m nominal progress
  and requests replanning.
- A newly observed 9.8 m target satisfies a 0.5 m conservative tolerance.
- A 0.5 m improvement under a 1 m threshold reports insufficient progress.
- Motion from 0 m to -1 m reports divergence and requests replanning.
- Missing action attempt/measurement/completion abstains.
- An occluded/persisted later target abstains; only a fresh active observation at the
  later memory tick can close feedback.
- Stale memory identity, invalid temporal containment, and output aliasing fail
  atomically; repeated valid calls are byte-identical.

## Verification evidence

- Windows MSVC `/W4 /WX` focused targets: **2/2 passed**.
- Windows Release repository regression: **278/278 passed**.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused targets: **2/2 passed**.
- Linux repository regression: **279/279 passed**.
- Linux ASan+UBSan focused targets with leak/halt checks: **2/2 passed**.
- Independent installed-SDK consumers pass on Windows and Linux and report ABI v230.
- Installed/source public-header parity: **229/229 headers identical**.
- ABI v230 public-header SHA-256:
  `7F8E5E749D403B95E91F56601AC0BCFFB4E8D901762A0E5F3DE019C730359C93`.

## Claim boundary

This round proves deterministic observation-feedback composition and progress
classification. It does not prove evidence-producer authenticity, physical action
execution, causal attribution, automated candidate regeneration, multi-cycle
convergence, general task success, controller or policy authority, collision freedom,
safety, hardware approval, deployment, runtime activation, or execution authority.

Machine-readable evidence is in
`data/round-567-observed-receding-horizon-feedback.json`.

