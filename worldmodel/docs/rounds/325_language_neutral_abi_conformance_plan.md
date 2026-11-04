# Round 325 preregistration: language-neutral ABI conformance

Round 324 is a Python reference. Publish a language-neutral canonicalization and
selection specification plus golden input/output vectors. Implement an independent
second verifier without importing Python project modules and compare it byte-for-
byte against the reference.

The conformance package must define UTF-8 JSON, key ordering, separators, newline,
number restrictions, SHA-256 scope, schema/version behavior, exact group matching,
state-field ordering, configuration identity, and abstention/error codes. Golden
vectors must include one supported selection, unsupported group, section tamper,
bundle-ID tamper, unit/frame mismatch, unknown schema, and missing state field.

The sealed harness must test:

1. identical bundle and configuration digests in Python and an independent
   JavaScript reference implementation;
2. identical supported/unsupported selection outcomes and error-code taxonomy;
3. rejection of NaN, infinity, duplicate JSON keys, noncanonical numbers, and
   Unicode/key-order edge cases;
4. golden-vector manifest hashes and replay in fresh processes;
5. no calibration/training imports in either verifier;
6. bounded startup work and memory;
7. unchanged bounded-safety parameter values;
8. explicit proposal-only, hardware-false, execution-false authority.

Passing may establish Python/JavaScript conformance to the declared canonical ABI.
It cannot establish C++/Rust/ROS equivalence, real-time deadlines, hardware safety,
deployment approval, or authority.

