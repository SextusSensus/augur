# Round 629 pinned ROS 2 DDS typed lifecycle bridge: sealed progress

Status: sealed; 10/10 gates passed

The ten gates were frozen before implementation. Official completion is now
**91.62%** (public shorthand 92%); actual training remains **2%**.

Environment discovery is complete:

- Host-native `ros2` is absent.
- Docker Engine 29.2.1 is available and its daemon is running.
- The official `ros:jazzy-ros-base` manifest resolves for Linux/amd64 to
  `sha256:1dfbed5c7ae2dcbe90f8689476adaac21c8da866738f44dec45c01669d91c40b`.
- The manifest reports the official image source revision
  `0038f1c3a11aa0fc573d698b39ab5c204aad5a40` and creation timestamp
  `2026-08-04T02:31:18Z`.
- The exact Linux/amd64 digest was pulled successfully and Docker reported the same
  digest after layer verification.
- A clean container reports `ROS_DISTRO=jazzy`, imports `rclpy`, and `ros2 doctor`
  identifies the active middleware as `rmw_fastrtps_cpp`. Installed RMW packages
  include `rmw_fastrtps_cpp`, `rmw_fastrtps_shared_cpp`, and `rmw_dds_common`.

No seal gate has passed yet because gate 1 also requires live graph introspection.
Independently executing ROS 2 nodes must still produce the required graph, lifecycle,
fault, installation, and regression evidence before this round can seal or change the
score.

The first interface slice is implemented but not yet gate-complete:

- `worldmodel_msgs` defines ten generated interfaces: immutable contract identity,
  durable contract announcement,
  typed vector, state, proposal, command/hold, acknowledgement, outcome, heartbeat,
  and fault/audit.
- A clean pinned container built the package with `rosidl` C, C++, Python,
  introspection, and Fast-RTPS type support.
- `ros2 interface package worldmodel_msgs` enumerates all ten types, and a clean
  Python process imports every lifecycle message.

Gate 2 is now closed. A clean pinned-container build executes eight nominal semantic
families (durable contract, state, proposal, command/hold, acknowledgement, outcome,
heartbeat, and fault/audit) and 35 atomic refusals. The refusals cover immutable identities, epoch,
authority, cycle/time/lifetime, family, channel order, dimensions, length, nonfinite
and out-of-bound values, hashes, decisions, acknowledgement/outcome semantics,
duplicate receipts, contract QoS/bounds/lifetime, fault severity, latch, and dispatch
prohibition. Evidence identity is
`9e3f80930d540d36c27ed02aac4fe4f27aa8f6acc6bbee3a65f5759ef4762174`.

Gate 1 is now closed by an actual Fast DDS run in the pinned image:

- Runtime graph introspection finds exactly `/state_source`, `/reasoning_client`,
  `/safety_gateway`, and `/virtual_device`.
- Five typed topics expose generated interface type hashes, expected publisher and
  subscriber counts, reliable delivery, and volatile durability.
- ROS Doctor reports Jazzy and `rmw_fastrtps_cpp` on Linux/amd64.
- Forty-nine consecutive state-to-proposal-to-command-to-acknowledgement-to-outcome
  lifecycles close with exact equal cycle sets, 247 lineage receipts, no semantic
  refusals, normal process exits, and false physical authority in every record.
- The deterministic audit passes 10/10 checks with evidence identity
  `cbe80df1e75aec2947fcc99dc341520cefcbdf5a5fc3029706289d302a4cf8fc`.

The live-graph slice closes two gates. Its 49 cycles remain explicitly scoped to one
arm/vendor path and are not reused as the broader conformance proof below.

Gates 3 and 4 are now closed by a separate manifest-driven Fast DDS run:

- Both `arm6_gripper` and `mobile_manipulator`, all four vendor layouts, all eight
  embodiment-scoped typed capabilities, and all 16 family/vendor paths execute.
- Sixty-four lifecycles close—four per family/vendor path—against the exact Round 628
  manifest identity. State, proposal, command, device, acknowledgement, and outcome
  cycle sets are identical.
- Transported state/proposal/command/device/outcome numeric arrays have exactly zero
  error. State, proposal, decision, device, and outcome parent receipts join exactly.
- All four nodes start and stop normally; semantic refusals are zero and physical
  authority is false in every record.
- The conformance audit passes 13/13 checks with evidence identity
  `740acb59d749bac44645b80b9d71d81601e324a2c78bf6221526204be2cdc438`.
- The current post-shadow implementation evidence has file SHA-256
  `51b8e0ee3e179bfc263c6a8fd2a684a0752605ce2357c0185f59bf338d024084`.

That active conformance slice closes gates 3 and 4 without being reused as shadow
evidence.

Gate 5 is now closed across the live connected graph:

- Thirty-two shadow cycles cover all 16 family/vendor paths twice.
- Every gateway decision is explicit `hold` with reason `shadow_mode` and empty
  channels, dimensions, and values; every connected device observes the same hold.
- State, proposal, hold, and device-observation cycle sets and receipt parents join
  exactly. Device commands, acknowledgements, and outcomes are all exactly zero.
- All nodes exit normally with zero semantic refusals and false physical authority.
- The audit passes 10/10 checks with evidence identity
  `249dcd34e2b94bea538779d2d0447733d43ef6a90a96dd51e3006264e0701102`
  and file SHA-256
  `cd119bbfbdfd8fe760865cfd98bad85a5a3ecfbfb1b579398acadfee005545dc`.

Five of ten seal gates now pass. The official score remains unchanged until QoS,
fault, restart/isolation, transformation, installation, and regression gates close.

Gate 6 is now closed by separate publisher and late-joining gateway processes:

- The exact contract is delivered after publication through reliable,
  transient-local DDS. Lifecycle and heartbeat traffic introspect as reliable,
  volatile, 500 ms lifespan, and 300 ms deadline; the lifespan probe is reliable,
  transient-local, and bounded to 250 ms.
- The expired lifespan sample is never accepted. Fast DDS delivered it in one
  exploratory run despite elapsed lifespan, so signed application validity remains a
  mandatory independent guard; the authoritative rerun did not deliver it.
- DDS raises 15 requested-deadline events after traffic stops.
- Only valid `(cycle, sequence)` pairs `(1,1)` and `(2,2)` advance. Expired, future,
  excessive-lifetime, invalid-clock-origin, and duplicate-sequence samples are five
  distinct refusals with unchanged cycle state.
- One valid heartbeat is accepted and one wrong-session heartbeat is refused. Both
  processes exit normally and all records deny physical authority.
- The audit passes 13/13 checks with evidence identity
  `c7c0e253f2969d11997b01e25d60c37f85d7309e321fb39b213807968ff57fc6`
  and file SHA-256
  `a4840e0ea606931e88e4d39acbb52377a7525cc326f79f4ced33424c53763c90`.

Six of ten seal gates now pass. Communication/process faults, restart/isolation,
transformations, installation, and complete regression remain open.

The semantic half of gate 7 is verified but does not close the gate:

- Three independently executing DDS injectors represent state, reasoner, and device
  roles. Each first establishes cycle 10, then injects delay, duplicate, reorder,
  corrupt identity, 1,024-channel oversize, and nonfinite payloads.
- All 18 role/fault products latch explicit semantic hold. Every latch has
  `dispatch_permitted: false`, preserves cycle 10, and maps to the expected expired,
  nonmonotonic, identity, channel-contract, or nonfinite fault class.
- No fault is accepted; all processes exit normally and all records deny physical
  authority. The audit passes 9/9 checks with evidence identity
  `4aeba5cee8f4fca0c3b576612bc34e5a6739104e2156b016a90634cb526daeef`
  and file SHA-256
  `a5fdcf6b3b3b325614d4eb8773745272646399ed88e0de6d120e8573253605bc`.

The process half of gate 7 is now verified:

- Nine independent heartbeat workers cover state, reasoner, and device roles crossed
  with kill, hang, and disconnect. Every worker is discovered before intervention.
- The launcher sends real `SIGKILL` to three workers and `SIGSTOP` to three workers;
  each exits 137 after cleanup. Three disconnect workers destroy their DDS publishers,
  remain alive, and exit normally with status 0.
- All nine missing-heartbeat conditions latch one semantic hold each. Every latch has
  false dispatch and zero command publications; all records deny physical authority.
- The process audit passes 9/9 checks with evidence identity
  `78d83542a3acd50a9717ce7880508777680bf9b6d37dd0b7da6fc49a7362768a`
  and file SHA-256
  `69837222bff8a9dc421f23ba272f03bbeee1c00ad6246106153a05c918fb4314`.

Together with the 18 semantic cases, gate 7 closes on 27 role/fault latches. Seven of
ten seal gates now pass. Restart/isolation, transformations, installation, and full
regression remain open.

Gate 8 is now closed by a real participant restart and domain-isolation sequence:

- Epoch 1 joins after the gateway, binds a fresh durable contract, and supplies 30
  accepted heartbeats. Its exit latches participant loss and semantic hold.
- After its transient publisher disappears, a newly launched late subscriber receives
  zero stale contracts.
- Epoch 2 emits five heartbeats before rebinding; all are refused. Its fresh contract
  then binds epoch 2 and 29 heartbeats are accepted. A replayed epoch-1 heartbeat is
  refused against bound epoch 2.
- A simultaneous publisher in ROS domain 142 remains invisible to the gateway in
  domain 141: zero alien heartbeats are seen.
- All processes exit normally, every record denies physical authority, and the audit
  passes 9/9 checks with evidence identity
  `235d9679102bf2ac082a1338a4a18961100b91b0034b7fc6c78d8824eca519fe`
  and file SHA-256
  `aef0f2cd7d4bcc9c3f90a59c2f8bdfcfec645c4254139b40001d30ba191e3ba2`.

Eight of ten seal gates now pass. Transformations plus installation/predecessor/full
regression remain open.

Gate 9 is now closed by composing six Round 628 numerical transformations with two
fresh middleware transformations:

- Vendor order, canonical channel order, axis sign, unit scale, clock origin, and
  capability order retain their prior six passing numerical proofs. Maximum inherited
  state/action errors are `1.249000902703301e-16` and
  `2.220446049250313e-16`.
- Normal node startup closes all 64 cycles. Reversed startup intentionally publishes
  one volatile state before discovery, then closes an exact contiguous 63-cycle
  suffix. Both populations cover all 16 paths with zero transport error, exact receipt
  lineage, zero refusals, and identical semantic identity
  `96be6d7243c1f84dfd5c7f2506929ec03b7d4a8204dc210187b4d0d07bde2de4`.
- Runtime introspection proves distinct Fast DDS participant GID sets while preserving
  semantics. Physical authority remains false.
- The transformation audit passes 10/10 checks with evidence identity
  `6880ed73ffd96400b43056835f8324aea4a9e2ddb3fda2c7e0d5c115ee8bfeb5`
  and file SHA-256
  `d8280f25eca0d2b1f220b525f026f743800a90d3ca2cd68f458696e1149bcb30`.

Gate 10 is closed and the round is sealed:

- A source-read-only clean container builds both ROS packages into a fresh `/tmp`
  install using the pinned image. The installed semantic and 64-cycle conformance
  executions are byte-identical to their source executions at SHA-256
  `4a22983d9b16d8f0fac28bc47cb0225a207029051347272059a743cd867945e0` and
  `51b8e0ee3e179bfc263c6a8fd2a684a0752605ce2357c0185f59bf338d024084`.
- The Round 624 predecessor audit passes all 8/8 gateway groups, and the Round 628
  predecessor suite passes 6/6 tests.
- A fresh host Release build passes with warning level 4 and warnings treated as
  errors. The fresh CMake install includes the complete ROS workspace, ten generated
  interface sources, bridge nodes, launchers, audit harness, and authoritative
  evidence.
- The independent final seal harness passes 9/9 authoritative evidence files and 83
  recorded evidence sub-gates while preserving `physical_execution_authorized: false`.
- The focused Round 629 CTest passes 1/1, and the complete registered regression
  passes **393/393 with zero failures in 850.70 seconds**.

All ten gates therefore pass. Evidence-gated scoring moves cross-robot embodiment
adapters 94% -> 96%, simulator/hardware integration 72% -> 78%, and independent
safety supervision 67% -> 72%. Overall completion moves **90.97% -> 91.62%**.

This proves maintained ROS 2 Jazzy/Fast DDS software transport for two virtual
embodiments. It does not prove a real driver, fieldbus, HIL, real robot, hard real
time, safety certification, electrical independence, or physical execution authority.
