# Round 532 progress: activation file-backend split

## Current result

The platform-specific exact-file operations have been removed from the ABI v195
session implementation and placed behind one internal backend contract. The Windows
backend retains the sealed Round 531 behavior: canonical declared-path equality,
non-inheritable handle, write/delete sharing exclusion, volume/file identity, length,
SHA-256, retained-handle re-observation, and exact-once close.

The Linux source path uses a close-on-exec root descriptor and `openat2` with
`RESOLVE_BENEATH`, `RESOLVE_NO_SYMLINKS`, and `RESOLVE_NO_MAGICLINKS`, followed by
device/inode, length, SHA-256, and content observation. The verified bytes are copied
into a close-on-exec anonymous `memfd`, marked executable, and sealed against write,
growth, shrinkage, and further seal changes. The sealed descriptor is then re-read and
required to be byte/digest identical to the source observation. The backend returns
`complete` only after this immutable executable snapshot exists; the original pathname
is never used as the execution object.

An internal authenticated-worker bridge now duplicates the active sealed descriptor
only when bundle identity, byte length, and SHA-256 all match the active binding. The
duplicate remains close-on-exec and caller-owned. The Linux process host consumes it
through `fexecve`, gives the child only stdin/stdout protocol pipes plus the executable
descriptor, applies address-space/process/core limits, parent-death termination, and
`no_new_privs`, then verifies the complete ready/infer/infer/shutdown transcript and
reaps the worker. No public raw-descriptor API was added.

## Evidence

- `native/worldmodel_activation_file_backend.h`;
- `native/worldmodel_activation_file_backend.cpp`;
- `native/worldmodel_activation_file_backend_harness.cpp`;
- `experiments/532_cross_platform_activation_backend_harness.py`;
- `data/round-532-cross-platform-activation-backend-construction.json`;
- Windows backend contract and both ABI v195 tests pass as native tests 198-200;
- the complete Windows Release build succeeds and the regression suite passes
  201/201 after the shared-source portability changes;
- after the shared SHA and Linux-host integration changes, the four focused Windows
  layout, activation-session, backend, and SHA-vector tests still pass 4/4;
- Docker Engine 29.2.1 with Ubuntu 24.04 natively builds the self-contained worker,
  portable SHA-256 harness, and activation backend harness;
- Linux SHA-256 known vectors pass;
- the Linux backend runtime harness passes all sealed-snapshot gates: no-symlink exact
  source resolution, immutable `memfd`, rejected write, stable repeated observation,
  exact-once close, copied-path alias rejection, and distinct missing-file outcome.
- the Linux `fexecve` integration harness executes that sealed descriptor, reproduces
  both deterministic inference steps, validates protocol digests/canaries/sequences,
  accounts resources, and reaps the worker;
- ten consecutive untraced Ubuntu 24.04 executions pass, in addition to a traced run
  proving the executed image is the anonymous authenticated descriptor.
- the production ABI path now passes begin-binding, internal identity/length/SHA-bound
  descriptor duplication, `wm_run_out_of_process_provider`, retained-snapshot final
  observation, activation finalization, and exact close; twenty consecutive untraced
  end-to-end runs pass;
- the end-to-end test exposed and removed a duplicated backend SHA-256 implementation
  containing an incorrect round constant. The backend now uses the same known-vector-
  verified portable implementation as the worker and Linux host.
- the Linux harness now generates a fresh P-256 key, signs the canonical catalog
  message, verifies its raw `(r,s)` signature through the OpenSSL 3 public-key path,
  routes the signed catalog, and carries that actual trust certificate through the
  production activation session; a cold post-build execution and twenty consecutive
  additional executions pass;
- a PID-namespace defect found by the cold-run gate was corrected: parent continuity
  is checked against the parent observed before `PR_SET_PDEATHSIG`, rather than
  rejecting PID 1, which can legitimately be the live harness inside a container.
- the complete Ubuntu 24.04 GCC build now succeeds with `-Wall -Wextra -Wpedantic
  -Werror`, including the shared library, every C ABI consumer, and both Linux
  integration harnesses;
- all 202 registered Linux tests pass, including separate robot and virtual OpenSSL-
  signed catalog-to-sealed-descriptor `fexecve` integrations, activation backend
  integration, and portable SHA-256 vectors;
- Linux shared-library consumers now receive explicit default ELF visibility through
  `WM_API`; this was proven by linking and executing every C consumer against
  `libworldmodel_action_filter.so`;
- the Windows-only BCrypt recovery harness is no longer compiled on Linux, while the
  platform-neutral layout contract and Linux-native process integration remain in the
  Linux inventory;
- clean cross-compiler validation also removed unsafe differently typed function-
  pointer casts, corrected platform scoping in restart recovery, and made canonical
  guard precedence explicit without weakening the warning policy.
- independently configured install-tree C consumers compile, link, load, and report
  ABI v195 on both Ubuntu/GCC and Windows/MSVC; all 194 installed public headers are
  byte-identical to their source counterparts on both platforms.

The available WSL registration cannot start because its Ubuntu virtual disk is
missing, but Docker supplies a real Linux-kernel runtime and proves the snapshot,
descriptor-execution, complete build, and complete regression gates. The Round 532
cross-platform activation scope is now sealed by full Linux and Windows evidence.
