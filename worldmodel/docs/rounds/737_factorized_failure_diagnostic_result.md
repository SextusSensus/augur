# Round 737: factorized decision-failure diagnosis

Round 737 examined the four Round 736 calibration states whose selected action had
more than `0.01` regret. It performed no model selection and earns no percentage
credit.

| Calibration diagnostic | Passing states | Failure states |
|---|---:|---:|
| Count | 124 | 4 |
| Member action agreement | 0.8038 | 0.6667 |
| Mean score margin | 11.2030 | 6.6308 |
| Peg–hole center distance | 0.4696 | 0.3973 |
| Normalized transition error | 0.3945 | 0.3815 |
| Selected/oracle action displacement | 0.1574 | 0.3876 |
| True utility span | 1.1515 | 0.1709 |

The failure is mixed but primarily decision-ranking related. Failed states have
lower ensemble agreement and smaller predicted margins, and occur closer to the
peg/hole regime. Their transition error is slightly *lower* than on passing states,
so improving global dynamics prediction is unlikely to repair them. The analytic
controller rescues none of the four failures.

The training sampler emphasized large-utility-span states. The next repair should
therefore preserve the verified dynamics model while training a near-tie decision
correction with balanced episode-step sampling, explicit emphasis on action pairs
whose true utility separation is near the epsilon boundary, and fresh selection and
calibration roles.

Independent verification passed 10/10. Evidence:
`adccd54e86b63b0bc721df5c4ae04a6fac9e4f3de6c5d7a32545b328a5033b99`.
Progress remains **60%**; outer and closed-loop evaluation remain denied.
