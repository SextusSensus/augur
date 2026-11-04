# Round 592 portable observed attachment memory ABI: sealed progress

Status: sealed on 2026-08-17  
ABI: v237  
Package version: 1.96.0

The Round 591 observed-only relation transaction is now available through a public
C17-compatible ABI. Callers supply immutable prior memory, force-aware proposal,
later observation, reconciliation, exact content identities, and base revision. The
shared library independently reconstructs the reconciliation before producing a new
caller-owned snapshot.

Justified attachment commits at revision + 1. Missed close commits support plus retry
intent. Rejected close commits support without retry. Unjustified attachment returns
a valid quarantine certificate whose output memory is byte-identical to the input.
Invalid, stale, duplicate, tampered, non-increasing, mismatched, reserved-field, and
aliased calls leave both outputs untouched.

## Verification

- Windows MSVC strict `/W4 /WX /permissive-` build passes.
- ABI v237 C layout and C++ integration tests: 2/2 passed.
- ABI v227 persistent-memory predecessor plus ABI v237: 4/4 passed.
- Isolated installation and external `find_package` C17 consumer build/run pass.
- Installed/source ABI v237 header SHA-256:
  `04B98FD39A469E0E902BDBE30136746A84AEC2722722061B151FBAC453D545BE`.
- All 236 installed public headers are byte-identical to source; nine deliberately
  uninstalled headers are internal-only.
- Round 591 Python reference remains green.

Score change: core contracts/SDK 98% -> 99% (+0.08 weighted), persistent environment
state 59% -> 61% (+0.20), verification 92% -> 93% (+0.07), and product onboarding
75% -> 77% (+0.04). Overall moves from 59.20% to **59.59%** (public shorthand 60%).
Actual training remains 2%, and the formal 60% trainable-open-system milestone is
not certified.

ABI v237 does not compute force closure, authenticate sensors, provide crash-durable
or distributed storage, authorize control, or prove perception, safety, hardware, or
deployment readiness. Its event link is a portable content identity, not a
cryptographic distributed ledger.
