# Round 644 External Evidence Trust and Attestation Progress

Status: sealed at 10/10 gates  
Date: 2026-08-19  
Entry completion: 94.40%  
Current completion: 94.40%  
Actual training: 2%

## Gate 1 — trust policy and external root-enrollment boundary — passed

- The policy binds the exact sealed Round 643 handoff infrastructure and freezes
  Ed25519, four evidence roles, four mandatory role-separation constraints, and a
  quorum of two signatures from two distinct external root owners.
- Revocation status is mandatory, may be at most 86,400 seconds old, and fails closed
  when unavailable.
- External anchoring is mandatory. Repository self-anchoring is forbidden.
  Development keys may exercise mechanics only and can never be production trusted.
- The two candidate roots are deterministic repository fixtures with valid 32-byte
  key material and matching fingerprints. They provide zero external signatures and
  do not activate production trust.
- Training, network access, hardware dispatch, deployment, and physical execution
  authority remain false. No authentic external evidence is accepted.
- Seal substitution, quorum reduction, revocation disablement, self-anchoring, root
  owner collapse, fingerprint substitution, fixture promotion, and physical-authority
  escalation fail closed. All 16/16 checks pass; registered test #457 passes, the
  strict MSVC build passes, and the fresh installed CLI launches without caller
  `PYTHONPATH`.
- Trust-policy receipt:
  `f7f3b749b925c1c81308889e8936a762e5de7cc17c0a77b0551462df47d98291`.
  Evidence identity:
  `b11a176fea9d0818162e80721fe3436e30b04d03f2134590118be3333eb1ec23`.

No percentage is awarded. This gate makes production trust requirements explicit and
machine-checkable; it does not supply external roots, authenticate evidence, execute
training, or authorize hardware.

## Gate 2 — campaign-owner production-key activation request — passed

- The request binds Gate 1 and the exact trust-policy receipt, fixes the
  `campaign_owner` role, owner, key identifier, Ed25519 public key, fingerprint,
  validity interval, nonce, and two-root quorum.
- A signature by the requested key over the exact request bytes proves possession of
  the private key. Key identity, owner, fingerprint, request digest, and signature are
  recomputed.
- Proof of possession is not production trust. The repository fixture supplies zero
  external-root attestations, so activation remains requested and unanchored.
- Gate 1 substitution, role or fingerprint substitution, quorum reduction, fabricated
  root attestations, fixture-origin relabeling, training-authority escalation, and
  proof-signature tampering fail closed.
- All 16/16 Gate 2 checks pass; tests #457–458 pass 2/2, the strict MSVC build passes,
  and the fresh installed CLI launches without caller `PYTHONPATH`.
- Activation-request receipt:
  `3e53cef9edbc60fbb2281508b43403c9523140bd4d6e6e860437f743bb37ce6f`.
  Evidence identity:
  `fa65851f8721b09d8b7cd77904ca89734935deb45dddbb787df8ab1b117e1099`.

Gates 1–2 pass 32/32 focused checks. External-root attestations remain 0/2;
production trust, authentic evidence acceptance, training, hardware dispatch, and
physical authority remain false. No percentage is awarded.

## Gate 7 — trusted external training-run evidence intake — passed

- The intake reads the checkpoint, optimizer state, and metrics payload bytes directly
  and recomputes all three SHA-256 identities and sizes rather than trusting manifest
  declarations.
- The optimizer and metrics payloads must bind the same run, eight completed steps,
  64 consumed samples, and the exact checkpoint digest. Eight finite losses must show
  improvement from first to last.
- The manifest binds Gate 6 provenance, the remote-environment receipt, campaign-key
  activation, dataset/config/workload digests, counters, and all payload identities.
  The campaign-owner development key signs the exact manifest.
- Valid integrity is not trusted external training. With fixture origin and 0/2 root
  attestations, the receipt accepts zero authentic runs and records no repository
  training execution.
- Lineage, counters, checkpoint identity, campaign owner, root claims, origin,
  execution authority, and signature tampering fail closed. All 16/16 checks pass;
  tests #457–463 pass 7/7, the MSVC Release build passes, and the fresh installed CLI
  launches without caller `PYTHONPATH`.
- Training-run intake receipt:
  `b4278c27f957f5f97cadd7561ce59dbf44ac646cc97d41b3739ecf59d818d743`.
  Evidence identity:
  `679281c8d67bac53a5fedf7185d990a324da9f8002fbe70d58533fe364ae6cff`.

Gates 1–7 pass 112/112 focused checks. Direct training-run artifact integrity and
counter consistency are now machine-verifiable, but the only exercised run is a
synthetic fixture. Authentic training remains 2%; production trust, trusted external
run acceptance, hardware dispatch, and physical authority remain false. No percentage
is awarded.

## Gate 8 — trusted evaluation, simulation, and hardware evidence intake — passed

- The intake reads three direct JSON payloads and recomputes their hashes and sizes:
  independent evaluation, simulator results, and hardware results.
- Four signatures are mandatory: the independent evaluator signs evaluation, the
  hardware operator signs simulator and hardware results, and the independent safety
  approver countersigns the same hardware payload.
- Exact fixture values bind 32 blind evaluation cases, 24 simulator trials, 12
  hardware trials, zero reported safety incidents, and explicit threshold/verdict
  fields. These are synthetic schema-exercise claims, not accepted real trials.
- Gate 7/payload substitution, evaluator-role substitution, missing safety
  countersignature, owner collapse, fabricated roots, fixture relabeling, and signature
  corruption fail closed. All 16/16 checks pass; tests #457–464 pass 8/8, the MSVC
  Release build passes, and the fresh installed CLI launches without caller
  `PYTHONPATH`.
- Multi-track evidence intake receipt:
  `2b1e05413d0eba30001f96e478ddd16cadde10a3f835e3551b445aa9291ec4f2`.
  Evidence identity:
  `24559321ffc4d49275addf06544fa55e55d88f0dc2953af4177a138a8bba6ba0`.

Gates 1–8 pass 128/128 focused checks. Three-track artifact and role-signature
integrity is machine-verifiable, but accepted authentic evaluation cases, simulator
trials, and hardware trials all remain zero. No safety approval, deployment approval,
or physical authority exists. No percentage is awarded.

## Gate 9 — zero-code trusted-evidence journey — passed

- One declarative JSON workflow and one CLI verify all eight preceding evidence gates
  in exact order. Each filename, schema, gate number, evidence identity, internal
  content hash, fixture boundary, and zero-production-trust state is checked.
- Evidence paths are single filenames resolved beneath an explicit evidence root;
  parent traversal is rejected. The workflow permits no user code, callbacks, or
  network access and operates in verification-only mode.
- A successful journey means `fixture_chain_verified_not_trusted`. It does not mean
  trusted external evidence was accepted, and all authentic run/case/trial counters
  remain zero.
- Operation reorder, identity substitution, path escape, user-code or callback
  injection, network enablement, trust promotion, and deployment-authority escalation
  fail closed. All 16/16 checks pass; tests #457–465 pass 9/9, the MSVC Release build
  passes, and the fresh installed CLI launches without caller `PYTHONPATH`.
- Zero-code journey receipt:
  `88b3043962008aa55dc6c140edfc21e5541f3670eb7e749880b313320f810aa2`.
  Evidence identity:
  `0ef89ac9b454f521c2e04a950b7171ab7b8922cfc47a7c7ee3cb0d70e50c0124`.

Gates 1–9 pass 144/144 focused checks. A user can now verify the complete fixture
trust journey without writing code, but no external roots, authentic runs, evaluation
cases, simulator trials, or hardware trials have been supplied. No deployment or
physical authority exists. No percentage is awarded.

## Gate 10 — packaging, complete regression, and Round 644 seal — passed

- The frozen pre-execution contract binds all nine gate evidence identities, nine
  Python modules, nine CLIs, sixteen templates, the Round 643 predecessor seal, 144
  focused checks, and the complete 465-test registry.
- All nine evidence files self-verify and all nine harnesses replay deterministically
  for 144/144 checks with stable identities.
- Source and fresh-install copies of all required modules, CLIs, and templates are
  byte-exact. Source and installed functional digests match.
- Strict Python compilation and an MSVC Release rebuild with `/WX` pass. The complete
  JUnit regression records 465/465 passing tests, zero failures, errors, or skips.
- The Round 643 seal remains self-verifying and unchanged. The zero-code journey is
  installed, while production trust, authentic evidence promotion, deployment, and
  physical execution remain false.
- Seal checks: 16/16. Total Round 644 focused/seal checks: 160/160.
- Round 644 seal identity:
  `a3e8963503fad6f4ce5aa1bf3158dadfd1b5764db63e96f05bf5a30aaf0ccf38`.

Round 644 seals at 10/10. This proves the external evidence trust and attestation
infrastructure is packaged, deterministic, regression-clean, and honest about its
current evidence boundary. It does not prove authentic training, evaluation,
simulation, or hardware execution. Overall completion remains 94.40%; authentic
training remains 2%, and no percentage is awarded.

## Gate 3 — independent evaluator-key activation request — passed

- The evaluator request binds Gate 2, the campaign-key activation receipt, and the
  trust-policy receipt while fixing the `independent_evaluator` role.
- The evaluator owner must differ from the campaign owner. The accepted fixture binds
  `independent-lab` independently from `external-company`.
- Ed25519 proof of possession covers the exact evaluator request, key fingerprint,
  validity interval, nonce, and two-root quorum.
- No blind target may be opened through this request. The repository fixture supplies
  0/2 root attestations and therefore activates no production trust.
- Gate 2 substitution, owner collapse, role/fingerprint substitution, quorum
  reduction, target-opening escalation, fixture-origin relabeling, and signature
  tampering fail closed. All 16/16 Gate 3 checks pass; tests #457–459 pass 3/3, the
  strict build passes, and the installed CLI launches without caller `PYTHONPATH`.
- Evaluator activation-request receipt:
  `7a6b60fe059303b96d97457a78f33f4566edcd385801cdd660ecc5359b3669ef`.
  Evidence identity:
  `06f11928a7e4b4d4952057fe12c43f2d153a8ac3976ce23bf30765d5d39236db`.

Gates 1–3 pass 48/48 focused checks. Campaign/evaluator independence and possession
are machine-verified; external-root attestations remain 0/2 and no production trust,
authentic evaluation, target opening, hardware action, or physical authority exists.

## Gate 4 — hardware-operator and safety-approver key activation requests — passed

- One lineage-bound request contains exactly the `hardware_operator` and
  `safety_approver` subjects and binds Gate 3 plus the evaluator, campaign, and trust
  policy receipts.
- Both subjects prove possession of separate Ed25519 keys over the exact same request.
  Campaign owner, evaluator owner, hardware operator, and safety approver are pairwise
  independent in the accepted fixture.
- Both fingerprints, owners, roles, validity intervals, nonces, and the two-root quorum
  are content-bound. The repository supplies 0/2 external-root attestations, so neither
  role receives production trust.
- Gate 3 substitution, owner collapse, role/fingerprint substitution, quorum reduction,
  hardware-authority escalation, fixture relabeling, and corruption of either proof
  fail closed. All 16/16 checks pass; tests #457–460 pass 4/4, the strict MSVC Release
  build passes, and the freshly installed CLI launches without caller `PYTHONPATH`.
- Hardware/safety activation-request receipt:
  `b56b7719c39c0aa2d56ec9e147b159674883797f1b444fcae2edaf4066d39638`.
  Evidence identity:
  `2bd12b62411b38aa1e8ebd937524e7d25c38e10bffc4eb018b382bead9b44b60`.

Gates 1–4 pass 64/64 focused checks. Four role identities now have mechanically
verified possession and separation, but all remain unanchored fixtures. No production
trust, authentic evidence, training, safety approval, hardware dispatch, deployment,
or physical authority is claimed. No percentage is awarded.

## Gate 5 — remote execution environment attestation intake — passed

- A vendor-neutral policy binds Gate 4, the exact workload, container-image and
  accelerator-runtime SHA-256 measurements, confidential-VM isolation,
  deny-by-default networking, a challenge nonce, and a 300-second freshness limit.
- The fixture attestor signs the exact canonical attestation with Ed25519. The
  verifier independently checks the key fingerprint, statement digest, signature,
  measurements, nonce, and issued-to-verified interval.
- Cryptographic signature validity is explicitly separated from hardware-rooted quote
  validity and production trust. The fixture has no hardware quote; therefore it is
  useful only for exercising the intake mechanics and is not authentic evidence.
- Lineage/workload/image substitution, nonce replay, staleness, network relaxation,
  fabricated quote promotion, and signature corruption fail closed. All 16/16 checks
  pass; tests #457–461 pass 5/5, the MSVC Release build passes, and the fresh installed
  CLI launches without caller `PYTHONPATH`.
- Environment-attestation receipt:
  `63f2018e7e05888cf889aba2f1d84b563fe94b18baa6ee1548915e2f310365cc`.
  Evidence identity:
  `f988464829ee0b70f024fa2abacbd11e1a46b4deab86a98447e9810a28ca1a32`.

Gates 1–5 pass 80/80 focused checks. The repository can verify the shape and
cryptographic mechanics of a remote-environment statement, but has not received a
hardware-rooted external quote. Production trust, authentic execution evidence,
training, hardware dispatch, and physical authority remain false. No percentage is
awarded.

## Gate 6 — anti-fixture provenance and witness chain — passed

- A content-addressed artifact descriptor binds identifier, media type, byte size, and
  SHA-256 identity without accepting mutable filesystem paths as provenance.
- Two ordered custody statements (`artifact_captured`, then `custody_handoff`) are
  signed by separately owned Ed25519 witness keys. Each full event, including its
  proof, is hashed into the next event, and timestamps must increase strictly.
- Every statement and the chain declare `repository_fixture`; each witness has zero
  external-root attestations. Valid fixture signatures therefore cannot be relabeled
  as authentic external evidence or production trust.
- Gate 5/artifact/link substitution, witness collapse, origin relabeling, chronology
  reversal, promotion-authority escalation, and signature tampering fail closed. All
  16/16 checks pass; tests #457–462 pass 6/6, the MSVC Release build passes, and the
  fresh installed CLI launches without caller `PYTHONPATH`.
- Provenance witness-chain receipt:
  `05682b4f2f85eb5f50b9fad11c9eb8bf3646395438d4a2042ae482b1883648e5`.
  Evidence identity:
  `77fcd38266e1ecb036973b5e1ee2f155e3772ae4e0fda30d4a27e9d05be06268`.

Gates 1–6 pass 96/96 focused checks. Artifact identity and fixture custody mechanics
are now machine-verifiable, but no externally anchored witnesses exist. Production
trust, fixture promotion, authentic evidence, training, hardware dispatch, and
physical authority remain false. No percentage is awarded.
