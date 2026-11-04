# Round 326 preregistration: corrected JavaScript public configuration view

Preserve Round 325 at 7/10 and its golden-manifest hash. Keep numeric lexeme
wrappers exclusively in the internal canonical AST. Compute bundle, section, and
configuration identities over that AST exactly as before. Before emitting a
result, recursively convert every numeric wrapper to its finite JavaScript number
value; reject wrappers outside numeric positions or nonfinite conversion.

Replay all Round 325 gates unchanged. Additionally require:

1. the internal configuration identity equals Python before unwrapping;
2. the public result contains no `__number__`, `raw`, or wrapper-shaped object;
3. re-encoding the public result is explicitly not used as canonical evidence;
4. exact numerical equality of both safety bounds and all monitoring-policy
   numbers;
5. Round 325 evidence and golden-manifest hashes remain immutable.

Passing may establish Python/JavaScript public-output conformance for the declared
ABI and golden vectors. It cannot establish C++/Rust/ROS equivalence, hard real-
time behavior, hardware safety, deployment approval, or authority.

