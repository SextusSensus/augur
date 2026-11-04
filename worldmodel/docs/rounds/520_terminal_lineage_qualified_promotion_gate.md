# Round 520: terminal-lineage-qualified promotion gate

## Result

**PASS.** ABI v184 composes the exact ABI v180 pre-renewal promotion state with the
exact ABI v183 terminal-lineage certificate and a sealed blocker manifest. All focused
gates pass, and the complete native suite passes **187/187** tests.

## Scoped blocker algebra

The preregistered clearable mask is $C=8175$. For pre-renewal mask $B_s$ and
lineage-renewal indicator $R_s$, ABI v184 computes

$$D_s = \begin{cases}B_s\cap C,&R_s=1\\0,&R_s=0\end{cases},\qquad
F_s=B_s\setminus D_s.$$

Therefore unrelated blockers are preserved exactly:

$$F_s\cap \bar C = B_s\cap \bar C.$$

## Evidence and controls

- Exact positive linkage renews all four declared strata and clears only mask 8175.
- A preservation control begins with mask 114671. ABI v184 clears 8175 and preserves
  coverage, dynamics, and uncertainty mask 106496 bit for bit; the stratum remains
  blocked.
- A complete negative retains one blocked stratum with cleared mask zero.
- Unavailable upstream evidence and output-capacity insufficiency remain distinct
  abstention causes.
- Stale/cross-run joins, resealed or reordered manifests, illegal clearance policy,
  mutated results, reserved fields, and aliased outputs are rejected atomically.

## Cross-layer binding

The ABI v180 shared terminal-cluster certificate identity and audit ID must equal the
ABI v183 terminal-cluster identity and audit ID. The blocker manifest also names the
exact content identities of both certificates. Similar metadata or timestamps cannot
substitute for this identity conjunction.

## Verification

- focused report: `data/round-520-terminal-lineage-qualified-promotion-gate.json`;
- focused harness: `experiments/520_terminal_lineage_qualified_promotion_gate_harness.py`;
- complete native suite: 187/187 passed;
- installed CMake SDK: external C consumer configured, compiled, linked, and ran;
- source/installed ABI v184 header SHA-256:
  `606482C0A90F957BCBF50529CA078167AE9296BCE6DF88335A8085EA7052C800`.

## Claim boundary

This is a finite, terminal-lineage-qualified **research promotion** result. It does not
prove causal learning, future persistence, arbitrary-environment generalization,
general robotics competence, or safety. It grants no controller, runtime, hardware,
policy, or execution authority.

