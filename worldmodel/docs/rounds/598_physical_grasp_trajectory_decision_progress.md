# Round 598 physical grasp trajectory decision: sealed progress

Status: sealed on 2026-08-17  
ABI: v243  
Package version: 2.2.0

ABI v243 independently analyzes two to four supplied grasp trajectories through ABI
v242, excludes every physically nonviable candidate, and recommends exactly one
survivor or abstains. For viable candidate $k$, it evaluates the declared
dimensionless functional

$$
J_k=w_g g_k+w_u u_k+w_d\frac{D_k}{E_0},
$$

where $g_k$ is normalized task cost, $u_k$ is peak grasp utilization, $D_k$ is
accumulated dissipative work, and $E_0>0$ is the energy reference. Nonviable
candidates cannot win regardless of goal cost.

The global minimum cost is found first. Only candidates within the declared cost
tolerance of that minimum enter deterministic secondary comparison by lower peak
utilization, lower dissipation, then explicit unique priority. This two-pass rule
prevents chained near-ties from making the answer depend on input order.

The nominal decision selects candidate `802` with score
`0.33311356243454271`. A cheaper but separating candidate is excluded in favor of the
viable alternative. When every candidate separates, the accepted result abstains and
contains no candidate recommendation. Goal-only and utilization-only weights produce
the analytically expected tradeoff.

## Verification

- Strict Windows MSVC `/W4 /WX /permissive-` build passes.
- ABI v243 layout and decision tests: 2/2 passed.
- ABI v227/v237/v238/v239/v240/v241/v242/v243 focused chain: 16/16 passed.
- Isolated installed-package C17 consumer builds and exits successfully.
- All 242 installed public headers are byte-identical to source.
- ABI v243 header SHA-256:
  `856BB31193423389122801F2F873604D658B932BCC9233DA2ABB530FB81C6165`.

Physical exclusion, all-invalid abstention, weight tradeoffs, utilization,
dissipation and priority ties, chained-near-tie global comparison, candidate
permutation, common rotation, nested analysis identities, malformed nested requests,
duplicate IDs/priorities, invalid cost inputs, replay, immutability, and atomic output
refusal pass.

Score change: causal/counterfactual search 55% -> 58% (+0.24 weighted),
multi-object/contact dynamics 49% -> 50% (+0.10), goal-conditioned planning/policy
76% -> 82% (+0.48), end-to-end benchmarks 52% -> 55% (+0.12), and verification
98% -> 99% (+0.07). Overall moves from 62.32% to **63.33%** (public shorthand 63%).
Actual training remains 2%; the formal 60% training milestone remains uncertified.

ABI v243 is a recommendation over supplied candidates and declared costs. It does not
generate trajectories, learn utility, perceive state, mutate observations, control a
robot, prove collision freedom, or authorize safety, hardware, deployment, runtime,
or execution. Independent current-state and safety revalidation remain mandatory.
