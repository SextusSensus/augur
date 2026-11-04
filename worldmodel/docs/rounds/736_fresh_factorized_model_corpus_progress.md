# Round 736: fresh factorized-model corpus

Round 736 has completed its fresh development collection under the frozen factorized
belief/value preregistration. The corpus contains 80 episodes, 640 decision states,
and 5,120 exact counterfactual transitions from five disjoint seed blocks.

| Role | Blocks | States | Status |
|---|---:|---:|---|
| Fit | 0–2 | 384 | authorized for tensorization/training |
| Selection | 3 | 128 | sealed |
| Calibration | 4 | 128 | sealed |
| Future outer | 5–6 | not collected | forbidden until calibration passes |

Independent verification passed 15/15 checks. Reset, live restore, and branch replay
errors are all exactly zero; utilities were independently recomputed; all physical
tensors are finite; and no Round 729/734 records entered the new roles. Evidence:
`0ca4a3bd0d78c5dd91ba3e4fb13c89cf357b24d3aebdd65b1668e5d2278c48b7`.

Fit-only tensorization subsequently passed 14/14 checks. Three independent
546,063-parameter models then completed exactly 10,000 optimizer steps each, for
30,000 total steps with zero retries. Training verification passed 16/16 checks,
including checkpoint integrity, distinct parameter states, exact candidate
permutation equivariance, and zero decision-loss gradient into the dynamics-mode
subsystem. Training evidence:
`c95b55e88f3825f8e99b9858a691113552ecc02b20a2394c742ff330fcef4f9e`.

The selection role is now authorized to open once. Calibration remains sealed until
the aggregation is frozen and independently verified.

Selection opened once after training verification. The one-standard-deviation
lower-confidence bound won with epsilon-optimal rate `0.96875` and mean regret
`0.029101`; independent selection verification passed 10/10.

Calibration then opened once. Three of four gates passed:

| Calibration gate | Result | Requirement | Verdict |
|---|---:|---:|---|
| Epsilon-optimal rate | 0.96875 | >= 0.97 | fail |
| Mean regret | 0.005103 | <= 0.01 | pass |
| Posterior/base transition error ratio | 0.341699 | <= 0.90 | pass |
| Success expected calibration error | 0.000092 | <= 0.10 | pass |

Calibration rejection was independently recomputed and passed 11/11 verification
checks. Evidence:
`3e701e9d3fe406c1fdd52ba05a731503df1fd500c6bcf773dc074f9862c55dab`.
Outer collection is denied.

Verified overall progress remains **60%** because G4 requires every frozen gate to
pass before fresh closed-loop evaluation.
