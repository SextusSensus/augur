# Post-portability research boundary

## Status after Round 423

The native stack now has continuous portable representations for logical ABIs v50-v67,
ending in bounded hybrid scenario trees. This is substantial infrastructure: structured
physical state, action intent, embodiment mapping, calibrated transforms, temporal and
dynamic constraints, actuator/energy/error envelopes, nonlinear residual tubes, hybrid
resets, sequences, branch coverage, and supplied scenario trees can be validated,
serialized, content-bound, and reconstructed.

It is not yet a general world model. In particular, the scenario tree is a topological
set of possible supplied futures. It has no probability measure, learned transition
density, likelihood update, calibrated branch mass, scenario discovery mechanism, or
risk functional. Therefore it cannot yet justify expected-cost planning, chance
constraints, tail-risk optimization, or probabilistic claims about the environment.

## Next scientific boundary

The next dependency is a **probability measure over a validated physical scenario tree**.
For every parent node \(i\), outgoing branch probabilities \(p_{ij}\) must satisfy

\[
p_{ij}\in[0,1],\qquad
\sum_{j\in\operatorname{out}(i)}p_{ij}=1.
\]

The path probability of a leaf \(\ell\) is

\[
P(\ell)=\prod_{(i,j)\in\operatorname{path}(\ell)}p_{ij},
\]

and the leaf masses must conserve total probability:

\[
\sum_{\ell\in\mathcal L}P(\ell)=1.
\]

Because binary floating point cannot prove exact decimal conservation in general, the
native contract will carry fixed-point integer masses with an explicit denominator
\(D\). Conservation is then exact over integers; conversion to real probabilities is a
derived presentation operation.

## Separation of concerns

The measure certificate will accept externally supplied branch masses only when they are
complete, topology-bound, and exactly conserved. It will not claim that those masses are
empirically calibrated. A later learning layer must estimate them from causally isolated
data and pass proper-scoring, calibration, shift, and held-out mechanism tests.

This separation is deliberate:

1. logical probability algebra and topology binding can be proven without training;
2. probability estimation requires data and must remain separately falsifiable;
3. risk-aware action selection must not proceed until both algebra and calibration pass.

## Capability sequence

1. exact scenario-measure algebra over supplied ABI v67 trees;
2. dimensioned leaf outcome/cost attachment;
3. expected value, chance violation, and CVaR queries;
4. learned/calibrated branch-mass estimator;
5. risk-aware counterfactual action comparison;
6. receding-horizon closed-loop validation in virtual and later physical systems.

No step grants runtime, hardware, safety, or execution authority by itself.
