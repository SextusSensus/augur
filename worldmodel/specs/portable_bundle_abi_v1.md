# Portable rotational-safety bundle ABI v1

Canonical bytes are UTF-8 JSON with recursively lexicographically sorted object
keys, no insignificant whitespace, lowercase JSON literals, Python-compatible
escaped strings, preserved canonical numeric lexemes, and one trailing LF.
Duplicate object keys, NaN, infinity, negative zero, redundant fractional zeros,
and exponent spellings are invalid in this ABI profile.

SHA-256 section identities cover the canonical bytes of each section. `bundle_id`
covers the canonical top-level object with `bundle_id` omitted. Configuration ID
covers the canonical configuration with `configuration_id` omitted.

Selection is an exact tuple of sensor device, estimator version, motion regime,
and embodiment. There is no nearest-group fallback or unit conversion.

Error codes are:

- `noncanonical_json`
- `duplicate_key`
- `invalid_number`
- `schema_mismatch`
- `section_integrity`
- `bundle_identity`
- `unit_or_frame_mismatch`
- `authority_mismatch`
- `unsupported_group`
- `missing_state_field`

All successful outputs remain proposal-only with runtime, hardware, and execution
authority false.
