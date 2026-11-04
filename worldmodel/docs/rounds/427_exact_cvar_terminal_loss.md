# Round 427: exact CVaR of terminal loss

## Result

**PASS.** Logical ABI v91 derives conservative VaR and CVaR intervals for dimensionless
terminal loss from exact ABI v88 leaf masses, ABI v89 loss intervals, and identity-bound
ABI v90 expected-loss aggregation.

## Discrete convention

VaR is the lower quantile: the smallest loss whose exact cumulative mass is at least
\(\alpha\). Equality at a probability atom selects that atom. CVaR uses the
Rockafellar-Uryasev objective evaluated over all distinct leaf endpoints, separately for
lower and upper losses, with outward-rounded arithmetic.

## Evidence

- exact confidence levels 1/2, 3/5, and 4/5 pass on unequal leaf masses;
- VaR agrees exactly and CVaR contains independent 100-digit Decimal enumeration;
- atom equality and tied loss values are deterministic;
- CVaR bounds dominate corresponding expected terminal-loss bounds;
- invalid confidence ratios, stale measure/outcome/aggregation identities, dimensional
  relabeling, nonfinite loss, and physically abstaining parents reject atomically;
- action ranking, safety, runtime, hardware, and execution authority remain false;
- package 0.91 exports C17 ABI v91 and the native suite passes 94/94.

Verifier: `experiments/427_exact_cvar_terminal_loss_harness.py`. Receipt:
`data/round-427-exact-cvar-terminal-loss.json`.

## Claim boundary

This proves tail-risk arithmetic over supplied probabilities and supplied terminal-loss
intervals. It does not validate those inputs empirically, compare candidate actions, or
establish safe control.
