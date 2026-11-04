# Round 321 preregistration: anytime coverage-drift monitoring

Rounds 318 and 320 depend on exchangeability between calibration and deployment.
Add a groupwise sequential monitor over bound exceedances. For nominal
miscoverage `alpha`, use a preregistered Bernoulli likelihood-ratio e-process with
alternative exceedance probability `q > alpha`. At each labeled deployment pair,
multiply by `q/alpha` for an exceedance and `(1-q)/(1-alpha)` otherwise. Under any
stationary exceedance probability at most `alpha`, this is a nonnegative
supermartingale; Ville's inequality permits an anytime alarm at `E >= 1/delta`.

The monitor must be diagnostic and gating, never authority-granting. When a group
alarms, its calibrated orientation or jerk bound becomes unavailable until a new
disjoint calibration artifact is supplied; silently resetting evidence is
forbidden. Unsupported groups abstain before monitoring.

The sealed harness must test:

1. exact e-process factors and log-space accumulation;
2. no alarm on declared in-rate sequences and early alarm under sustained drift;
3. prefix/optional-stopping invariance and deterministic replay;
4. independent state per device/version/regime and artifact calibration ID;
5. explicit unavailable dispatch after alarm and no silent reset;
6. synthetic repeated-population false-alarm frequency below the declared delta;
7. malformed outcomes/order/artifact changes, finite work, hashes, and
   non-granting authority.

Passing may establish anytime-valid detection under the declared Bernoulli
stationarity assumptions. It cannot prove deployment exchangeability, detect
unlabeled errors, validate reference truth, guarantee hardware safety, or grant
authority.

