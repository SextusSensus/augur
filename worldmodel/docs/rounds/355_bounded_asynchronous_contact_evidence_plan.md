# Round 355 preregistration: bounded asynchronous contact evidence transport

## Motivation

ABI v24 requires every calibrated contact record at one horizon timestamp. Real robot
sensors arrive from distinct clock domains with bounded timestamp error and latency.
ABI v25 will add a conservative transport boundary before ABI v24. It will not relabel
capture-time evidence as horizon evidence, interpolate without a model, estimate clock
offsets, or process raw sensor packets.

## Clock and age model

For record $m$, the declared sensor timestamp is $\hat t_m$ and its certified absolute
clock error is $\epsilon_m\geq0$. Its physical capture time lies in

$$
t_m\in[\hat t_m-\epsilon_m,\hat t_m+\epsilon_m].
$$

For requested common epoch $T$, the elapsed-time interval is therefore

$$
D_m=[d_m^-,d_m^+]
=[T-\hat t_m-\epsilon_m,\;T-\hat t_m+\epsilon_m].
$$

ABI v25 accepts only $0\leq d_m^-\leq d_m^+\leq d_{max}$. Thus an interval that may
come from the future, or whose oldest possible capture exceeds the declared transport
horizon, abstains. Arrival time and capture time remain distinct typed quantities.

## Declared transport enclosure

Each sensor/contact transport model declares contact-frame component acceleration
bounds $A^k_m=[a^{k,-}_m,a^{k,+}_m]$. For interval arithmetic
$X\otimes Y=[\min(x^-y^-,x^-y^+,x^+y^-,x^+y^+),\max(\cdots)]$ and Minkowski addition
$X\oplus Y=[x^-+y^-,x^++y^+]$, horizon velocity is enclosed by

$$
V^k_m(T)=V^k_m(t_m)\oplus(A^k_m\otimes D_m).
$$

With contact-frame normal component $k=n$, signed gap is enclosed by

$$
G_m(T)=G_m(t_m)
\oplus(V^n_m(t_m)\otimes D_m)
\oplus\tfrac12(A^n_m\otimes D_m^2),
$$

where $D_m^2=[(d_m^-)^2,(d_m^+)^2]$ because elapsed time is nonnegative. This is a
sound constant-acceleration-set enclosure. It is generally conservative because the
same uncertain elapsed time appears more than once; ABI v25 makes no tightness or
optimality claim.

Transported records carry timestamp $T$ and otherwise retain observation, sensor,
calibration, contact, frame, units, visibility, and validity identities. The entire
capture-time interval must lie inside the calibration validity interval. The complete
transported set is then evaluated by unchanged ABI v24 intersection, calibration-width,
mode-box, atomic-publication, and authority semantics. Transport does not widen a
calibration's certified measurement-width allowance: v24 width checks apply to the
transported interval, so excessive model/clock uncertainty abstains.

## ABI-v25 requirements

- at most 8 contacts and 32 records/models, with exactly one identity-matched model
  per record;
- finite ordered acceleration bounds, clock errors, capture and arrival timestamps;
- arrival no earlier than the latest possible capture and no later than request time;
- earliest possible capture no earlier than a caller-declared per-identity accepted-
  capture watermark;
- nonnegative bounded elapsed-time intervals and full calibration-validity enclosure;
- outward conservative interval transport followed by unchanged ABI-v24 fusion;
- no out-of-sequence replacement, extrapolation beyond the declared age, partial
  publication, hidden midpoint propagation, heap allocation, or output/input overlap;
- proposal-only, runtime-false, hardware-false, execution-false authority.

## Sealed gates

1. independent exhaustive scalar endpoint reference encloses sampled admissible
   constant-acceleration trajectories for gap and all velocity components;
2. zero clock error/zero acceleration reduces exactly to deterministic constant-
   velocity transport, while zero age is exact identity transport;
3. two asynchronous sensors transport to one epoch and compose through ABI v24 and
   ABI v23 with exact identity/provenance and atomic commit;
4. wider clock, acceleration, and age bounds widen or preserve every output interval;
5. transported boxes crossing an ABI-v16 hybrid threshold abstain rather than using a
   favorable midpoint;
6. possible-future, excessive-age, late-arrival, out-of-order, calibration-validity,
   missing/duplicate/wrong-model and transported-width cases abstain;
7. record/model/calibration permutation preserves identity-keyed transported,
   fused, and downstream results;
8. every ABI-v24 and downstream solver/support/actuator/thermal/source failure retains
   no-write atomic rollback;
9. malformed identity/frame/unit/time/nonfinite/order/capacity and top-level/deep
   alias contracts fail without writing any output;
10. byte-deterministic replay, allocation-free warning-clean C17 ABI v25, ABI v1-v24
    package integrity, empirical timing disclosure, and nongranting authority.

## Negative controls

- Relabeling an old record to $T$ without interval transport must disagree with the
  independent trajectory enclosure when normal velocity is nonzero.
- Transport using only nominal age must fail to enclose at least one admissible clock-
  endpoint trajectory when $\epsilon_m>0$.
- A midpoint that remains in one contact mode while the transported box crosses a
  threshold must not publish.

## Claim boundary

Passing may establish sound finite interval transport under caller-declared bounded
clock error and constant-acceleration sets, plus correct composition with the sealed
synchronous pipeline. It cannot establish clock synchronization truth, acceleration-
bound truth, arbitrary nonlinear motion, rotation of contact frames during latency,
correlated uncertainty tightness, stochastic filtering, delayed-state smoothing,
out-of-sequence correction, perception or calibration truth, real-time/WCET behavior,
hardware safety, deployment, or execution authority.
