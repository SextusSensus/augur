# Round 627 declarative company robot adapter: sealed progress

Status: sealed on 2026-08-17  
Predecessors: sealed Rounds 624-626  
Boundary: declarative software portability across virtual vendor layouts

## Verified slices

- One immutable, SHA-256-identified configuration maps names, joint enumeration,
  units, axis signs, zero offsets, frames, timestamps, effort scaling, and command
  encoding without vendor code hooks in the adapter.
- Alpha publishes degrees in `[shoulder, elbow]`; Beta publishes signed, offset ticks
  in reordered `[elbow, shoulder]`. Independent devices produce 30 samples each.
- All 60 vendor states map to the same canonical SI trajectory. Maximum cross-vendor
  state error and command round-trip error are both `5.551115123125783e-17`, below
  the frozen `1e-10` tolerance; all 60 state receipts are unique and source-bound.
- Real Round 624 virtual-active sessions produce three decisions, vendor commands,
  acknowledgements, and outcomes for each vendor. Shadow sessions produce exact hold
  and zero vendor commands. Physical authority is false in every artifact.
- Unknown, duplicate, or missing joints; missing/extra fields; wrong frame; nonfinite,
  stale, future, replayed, reordered, out-of-range, config-mismatched, and digest-
  corrupted inputs refuse atomically. Invalid action and nonbijective configuration
  also refuse without advancing state.
- Joint permutation, axis-sign change, equivalent unit rescaling, and time-origin
  shift preserve canonical state and action exactly.
- Crash, hang, malformed, oversized, and nonfinite adapter/device output are bounded,
  classified, and submitted to the independent gateway. Each produces a named
  adapter/device hazard, persistent latch, exact hold, and zero dispatch authority.
- The Round 624 predecessor Gauntlet still passes all eight gate groups after adding
  explicit untrusted `adapter` and `device` fault-report roles.
- Strict warning-as-error Release build, fresh installation, focused CTest 1/1, and
  the complete suite pass 386/386 in 838.19 seconds.
- Source and installed-package executions produce byte-identical evidence at SHA-256
  `DD74971737936F04CD1B531859C9779DAB14C9B44DDA929F7BF96F83B9AAF9F0`.

## Seal audit

- Gates 1-5: frozen schemas/configuration, two independent layouts, 60 canonical
  states, source-bound receipts, and bidirectional action equivalence pass.
- Gates 6-9: real gateway lifecycle, shadow non-dispatch, complete atomic-refusal
  matrix, bounded process latching, and four metamorphic transformations pass.
- Gate 10: installed artifacts, strict build, predecessor audit, focused test, and
  complete 386-test regression pass.

Score change: cross-robot embodiment adapters 80% -> 88% (+0.40), simulator/hardware
integration 64% -> 68% (+0.20), and independent safety supervisor 60% -> 62%
(+0.10). Overall moves from 89.52% to **90.22%** (public shorthand 90%). Actual
training remains 2%.

This establishes configuration-only portability between two virtual two-joint vendor
interfaces. It does **not** establish arbitrary-robot support, a real vendor SDK,
ROS 2, CAN/EtherCAT/serial drivers, network QoS, hard real time, HIL, actuator
calibration, electrical safety, safety certification, real hardware, or physical
execution authority.
