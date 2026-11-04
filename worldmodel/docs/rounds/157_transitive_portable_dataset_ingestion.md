# Round 157: Transitive Portable Dataset Ingestion

Date: 2026-08-10  
Decision: accepted, 8/8 gates  
Training calls: 0

## Outcome

Round 157 makes a path-bearing canonical dataset project self-contained. The
public `create` command now ingests every checksum-bound record artifact named
by a portable dataset manifest, rewrites paths into the operator project,
rebinds the envelope policy to the ingested manifest, and preserves the exact
record bytes.

The project remains valid after the original source directory is deleted and
the entire project is relocated. Validation checks the ingested record files,
not only their manifest.

## Portable manifest 1.1

`worldmodel-recursive-dataset-manifest/1.1` adds a required relative `path` to
each role artifact:

```json
{
  "role": "fit_observational",
  "path": "fit_observational.jsonl",
  "sha256": "..."
}
```

Every nonempty dataset role must have exactly one artifact. Paths must be
relative to the source manifest directory. Legacy `1.0` manifests remain
readable for historical fixtures but do not claim transitive portability.

## Ingestion transaction

For a portable manifest, `create` performs the following before writing the
project:

1. validate the dataset manifest and its distinct role coverage;
2. resolve each dependency inside the source manifest directory;
3. verify existence and SHA-256;
4. reject unsafe role names, absolute paths, and resolved traversal;
5. verify that source policy lineage names the source manifest hash;
6. rewrite paths to `inputs/dataset_artifacts/<role>.jsonl`;
7. copy record bytes unchanged;
8. canonicalize the ingested manifest;
9. rebind policy lineage to the ingested manifest hash; and
10. bind the rewritten manifest and policy hashes into `project.json`.

This rewrite changes packaging metadata only. It does not alter records,
physical values, roles, or labels.

## Gauntlet evidence

The eight accepted gates prove:

1. the portable `1.1` manifest has three relative, verified role dependencies;
2. four top-level inputs and three transitive record files are ingested, with
   two metadata manifests rewritten and all record bytes preserved;
3. deletion of the source directory plus project relocation does not break the
   create/validate/resolve/inspect lifecycle;
4. different source locations yield byte-identical ingested inputs and packages;
5. post-ingestion record tampering is rejected;
6. absolute, traversal, missing, hash-mismatched, duplicate-role, and
   incomplete-role dependencies are rejected before project creation;
7. mismatched source policy lineage is rejected before project creation; and
8. no training or deployment authority is introduced.

The portable pilot readiness identity is `daea856f82df423b`.

## Boundary and next proof

Accepted claim: small path-bearing JSONL dataset dependencies are safely
ingested, lineage-bound, source-independent, relocation-stable, and
integrity-checked without training.

Not accepted: large-corpus streaming-copy behavior, generic semantic
re-derivation from the ingested records, independently collected robot data,
trained weights, predictive evaluation, simulation eligibility, or hardware
approval.

Round 158 should stream the ingested portable JSONL files and re-derive role
counts, required-field validity, finite values, action/mechanism/depth coverage,
contact balance, position/speed maxima, and envelope-policy classifications.
Manifest or policy declarations that disagree with records must be rejected.
