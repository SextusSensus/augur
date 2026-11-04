# Rounds 720–721: on-policy contact expansion result

Round 720 collected 48 Peg-only training episodes under the frozen Round 719 policy,
producing 384 states and 3,072 exact counterfactual candidate outcomes. Every record
is training-role only. Reset, live restore, and selected-branch replay errors are all
exactly zero. Independent corpus verification passed 18 of 18 checks with evidence
`e9d4cc720f3ec1d316f5d34c5c75a57b2e2d898311a77c379cda759ed973493f`.

Round 721 aggregated those states with 480 existing Peg training states. Feature
verification passed 14 of 14 checks, and three expanded contact experts completed
12,000 fixed optimizer steps. Training verification passed 15 of 15 checks with
evidence `b4b62dcf0635e23f13f615fd1833ed1c34fff2f679fd9db877f5c95dc7b8cfed`.

Fresh closed-loop development produced the strongest result so far. All 11 integrity
checks passed and nine of ten G4 gates passed:

| Task | Mean regret | Mean true advantage | Epsilon-optimal rate |
|---|---:|---:|---:|
| PickCube-v1 | 0.00000058 | 0.001439 | 1.000000 |
| PushCube-v1 | 0.004500 | 0.111394 | 0.948052 |
| PegInsertionSide-v1 | 0.000454 | 0.392080 | 0.989583 |

Pooled epsilon-optimal rate is `0.981413`, mean regret is `0.001450`, and mean true
advantage is `0.172324`. For the first time, every task passes the strict `0.005`
mean-regret gate. The only failure is behavioral diversity: 32 of 36 rather than all
36 episodes selected more than one distinct physical action.

All four constant-action episodes have zero selected oracle regret. Three expose a
distinct alternative within the existing `0.005` model-score epsilon band. The fourth
is a contact stall in which the model strongly favors persistence. This motivates a
parameter-free liveness layer: epsilon-near novelty for smooth tasks and an
anti-stiction distinct-action pulse for contact when the selected action repeats the
previous command. Round 721 outcomes inform this architectural diagnosis only; they
do not select a new numeric coefficient.

Development evidence:
`0099dbc555179932c861ca12d5e2aad1b1b3f580d65fd75f86cd4e3376831ea0`.
Progress remains **60%**, G4 remains denied, and protected Round 684 remains unopened.

