# Round 482: persistent-evidence physical-context reconstruction

## Result

PASS. ABI v146 reconstructs the complete persistence-evidence provenance chain before
recovering physical context. It replays ABI v145 from ABI v143, proves that the
supplied ABI v140 gate is the trajectory's final gate, rebuilds that gate from ABI
v139, and compares every inherited source-dependent regime stratum byte-for-byte.

The focused fixture recovers:

| Context field | Recovered value |
|---|---:|
| embodiment ID | 55001 |
| action-space ID | 55002 |
| clock-domain ID | 17 |
| calibration identity | 18276006400976881377 |
| final evaluation partition | 46807 |

The complete threshold labels, collection qualification vector, and per-regime
sensitivity rows are retained, so the reconstructed matrix remains interpretable
without consulting an unbound external threshold list.

## Verification

- Native C/C++ suite: 149/149 passed.
- Focused ABI v146 verifier: all eight gates passed.
- ABI v145 certificate and summary replay exactly from the supplied ABI v143 source.
- The supplied ABI v140 gate is content-identical to ABI v143's final gate identity.
- ABI v140 replays byte-for-byte from the supplied ABI v139 audit and embedded policy.
- Every regime key and inherited source-dependent coverage stratum matches exactly.
- Crossed trajectories, nonfinal gates, changed summaries, altered inherited strata,
  changed physical contexts, hidden regimes, reserved fields, and aliases reject
  atomically.
- Repeated reconstruction is byte-deterministic.
- Installed package version 1.46.0 exposes ABI v146.
- An independent installed-package C consumer configured, compiled, linked, and ran.
- Installed and source ABI v146 headers are byte-identical (SHA-256
  `1F3A0CDCA5BF3AC9B29FDC7B3A638392B0CF6F88310737C2FD5877B157A73E5A`).

Machine-readable evidence is in
`data/round-482-persistent-evidence-physical-context-reconstruction.json`.

## Claim boundary

The recovered context describes where the persistence evidence came from. It does not
prove compatibility with a proposed robot action, clock freshness, minimax
optimality, safety, controller authority, hardware approval, or execution authority.

