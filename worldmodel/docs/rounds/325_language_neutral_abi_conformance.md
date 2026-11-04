# Round 325: Python-JavaScript ABI conformance

## Result

Withheld: **FAIL, 7/10 preregistered gates**.

The sealed artifact is
`data/round-325-language-neutral-abi-conformance.json`; the generated golden
manifest is `data/round-325-abi-golden-manifest.json`.

## Passing evidence

The independent JavaScript parser preserves numeric lexemes for hashing, rejects
duplicate keys and malformed/noncanonical JSON, verifies section and bundle
identities, and implements exact group/state outcomes. All four negative bundle
vectors pass: section tamper, bundle-ID tamper, unit/frame mismatch, and unknown
schema. All five edge vectors pass: NaN, infinity, duplicate keys, redundant
numeric zeros, and noncanonical key order. Unsupported selection, missing-state
taxonomy, fresh-process replay, import isolation, bounded startup, hashes, and
non-granting authority also pass.

## Failed gates

Numeric lexeme wrapper objects used internally by the JavaScript canonical parser
leak into its public configuration. Thus `11145000.0` and `0.00054` are returned
as `{__number__, raw, value}` objects rather than plain JSON numbers. This breaks:

1. public Python/JavaScript configuration conformance;
2. the combined Unicode/edge-output gate, because supported output is not valid;
3. unchanged numeric bounded-safety parameters.

The canonical parser and negative taxonomy are not the failed mechanism. Round
326 must retain the internal wrapper tree for hashing while producing a separate
recursively unwrapped public JSON view after identities are computed.

## Claim boundary

This round accepts no cross-language public-configuration claim. It preserves
evidence for canonical parsing, integrity/error vectors, and fresh-process replay.
It does not establish other-language equivalence, real-time performance, hardware
safety, deployment approval, or authority.

