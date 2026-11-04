# Round 566 goal-conditioned finite minimax action proposal: progress

Status: sealed  
ABI: v229

## Result

ABI v229 adds a portable, unit-bearing physical goal contract and evaluates up to
sixteen typed actions directly from their ABI v228 memory-rooted alternative future
worlds. For entity-position goals it computes a conservative weighted terminal
distance interval for every alternative, takes each action's worst upper distance,
and proposes only the unique finite-set minimax action.

The proposal certificate contains the selected typed action bytes. Exact score ties
and missing target entities abstain explicitly. Candidate permutation is
byte-invariant after canonical ordering by action ID.

## Verified behavior

- A three-action reach fixture selects the unique 0.5 m robust terminal-error action.
- A nominally perfect but wide `[3, 5, 7]` m prediction loses to an exact 4 m
  prediction for a 5 m goal because robust upper errors are 2 m and 1 m.
- Equal 1 m robust errors abstain with a two-way minimax tie.
- A missing target in any alternative abstains instead of dropping that branch.
- Candidate permutation produces the same certificate and summary bytes.
- Incompatible memory roots and stale candidate identities fail atomically.
- Output aliasing is rejected without partial publication.

## Verification evidence

- Windows MSVC `/W4 /WX` focused targets: **2/2 passed**.
- Windows Release repository regression: **276/276 passed**.
- Linux Ubuntu 24.04 / GCC 13.3 strict focused targets: **2/2 passed**.
- Linux repository regression: **277/277 passed**.
- Linux ASan+UBSan focused targets with leak/halt checks: **2/2 passed**.
- Independent installed-SDK consumers pass on Windows and Linux and report ABI v229.
- Installed/source public-header parity: **228/228 headers identical**.
- ABI v229 public-header SHA-256:
  `72094BE5D5389EBABE9FAE64538CEC084243A6CD171A9A3FFB8DB7178B6266A9`.

## Claim boundary

This round proves a unique minimax witness only over the supplied finite candidate
actions and supplied alternative futures. It does not prove candidate-set or scenario
completeness, global optimality, long-horizon planning, task success, prediction
accuracy, calibration, collision freedom, safety, policy/controller authority,
hardware approval, deployment, runtime activation, or execution authority.

Machine-readable evidence is in
`data/round-566-goal-conditioned-minimax-action.json`.

