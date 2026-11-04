# Round 630 Gazebo Harmonic ROS 2 closed-loop embodiments: sealed

Status: sealed; 10/10 gates pass

Official completion is **92.37%** (public shorthand 92%). Actual training
remains **2%**, and physical execution authority remains false.

## Gate 1 — pinned maintained engine — passed

- The derived image rebuilds identically at
  `sha256:d50d93a16542ae18b6f967ef1ed5b637ec720424b30a82e5ff4f0f003543cac0`
  from the exact Round 629 base digest.
- Runtime reports ROS 2 Jazzy and Gazebo Sim 8.11.0. The three top-level ROS/Gazebo
  packages match the preregistered binary versions exactly.
- The complete 1,190-line transitive package inventory hashes to
  `ce73a2f767e99df9ec21dae10b98ab529705e8ffc3af96a1dc484e437bd24749`.
- Separate headless server processes load `gz::physics::dartsim::Plugin`. Runtime logs
  prove the arm systems Physics, UserCommands, SceneBroadcaster, JointStatePublisher,
  and seven JointPositionControllers. The mobile world additionally loads Contact and
  DiffDrive. Both expose 45 services and their required measured/command topics.
- Thirteen raw process, service, topic, log, cleanup, and inventory files hash
  together to `9713e0d61889986df4b21af114b18a7ceb2d3264e9b15e5b610b1bdc78c2e7d6`.
- Bounded process-group shutdown proves that neither Gazebo server survives its
  probe. This closes a wrapper-child lifecycle defect found during the Gate 3 audit.

The first Gate 1 audit was intentionally rejected because adding the runtime probe
changed the candidate image. After rebuilding from the complete context, a second
rebuild preserved the exact image identity. A later audit also corrected the expected
contact topic from the requested short name to Gazebo's runtime-scoped sensor topic;
the actual Contact system and measured topic were already present.

## Gate 2 — independent embodiment models — passed

- The arm implements the exact sealed Round 628 frames and seven channels:
  `shoulder_pan`, `shoulder_lift`, `elbow`, three wrists, and `gripper_width`.
- The mobile body implements its exact two wheels, three arm joints, and gripper
  channel, plus a non-actuated fixed low-friction caster and a base contact sensor.
- Every channel matches the sealed joint kind, SI effort, velocity, and position
  envelopes. All links have positive mass, valid diagonal inertia, collision, and
  visual geometry. Frame-parent edges and controller coverage join exactly.
- The arm is a seven-edge serial revolute/prismatic tree with one root child. The
  mobile body has revolute/prismatic/ball joints and four root children, proving a
  materially different topology rather than a renamed clone.
- Gazebo's native SDF validator accepts both models, and both headless worlds complete
  1,000 iterations. No direct-state mutation plugin or prerecorded trace is present.

The initial arm draft was rejected because generic joint names and smaller local
limits did not implement the sealed Round 628 contract. The model was corrected; the
audit was not relaxed. A link-count-only distinctness check was also replaced by a
topology signature because both different bodies happen to contain eight links.

## Gate 3 — real dual transport — passed

- Both embodiments use the exact chain `Gazebo Transport -> ros_gz_bridge -> ROS 2/DDS
  -> generated Round 629 interfaces`. Introspection proves one generated publisher
  and one generated subscriber at each state and decision boundary, including ROS
  type hashes and the four expected live nodes.
- The common-image refresh accepted 1,949 arm receipt-preserving generated state frames after a generated
  decision crossed six bridged `Float64` actuator topics. Its maximum measured joint
  change was 0.3000327 rad.
- The mobile body accepted 1,742 receipt-preserving generated state frames after its
  generated decision crossed a bridged `Twist` command topic. Its maximum measured
  wheel-velocity change was 1.5000000 rad/s.
- Every accepted sink frame exactly matches a prior measured Gazebo conversion by
  cycle, receipt, and values. Both command paths produced measured motion, all
  authority flags remained false, and the audit found zero transport bypasses and
  zero direct-state mutations.
- Each embodiment runs in an independent DDS domain. Bounded process-group cleanup
  is verified before the next embodiment starts, eliminating leaked ROS/Gazebo
  processes rather than relying on domain isolation alone.
- Thirty-four raw graph, endpoint, process, log, topic, and JSONL artifacts hash to
  `c9843ed7b0b3171931638f7dc2c16a6fe2dff45d226e5c1fd2ca40f2e06c2aac`.
  Gate 3 and the refreshed Gate 1 evidence refer to the same candidate image.

Several attempted runs were rejected rather than counted: the ROS CLI daemon first
queried the wrong DDS domain; wrapper termination leaked child nodes; and independent
fresh-discovery calls intermittently missed endpoints. The final runner uses bounded
domain-local discovery and proves process-group cleanup. The independent audit was
not weakened.

## Gate 4 — closed lifecycle — passed

- Each embodiment completes 40 consecutive lifecycles, exceeding the preregistered
  minimum of 32: measured Gazebo state -> gateway-verified state -> reasoning proposal
  -> validated gateway command -> post-dispatch device acknowledgement -> next measured
  Gazebo state as outcome.
- All 80 lifecycles join exactly across state receipt, proposal SHA-256, decision
  SHA-256, device receipt, and outcome SHA-256. Every proposal, decision, receipt, and
  outcome is unique; accepted stale or duplicate cycles are zero.
- Outcomes are not copies of requested commands. Each is byte-for-byte the typed vector
  from a recorded post-command Gazebo `JointState`, and each outcome simulator timestamp
  is strictly later than its proposal-state timestamp.
- All 316 arm and 326 mobile measured-state timestamps are positive and strictly
  increasing. The refreshed arm evidence spans simulator time 11.874–28.642 s;
  mobile spans 2.636–8.100 s.
- Six generated lifecycle topics per body are observed with their concrete message
  types. Both isolated process groups clean up, node error/warning logs contain zero
  bytes, authority remains false, and the 24 raw artifacts hash to
  `13dae1f55ba644703d2c6ca221251a850d2bfbdd2d5e67fa4976ca951a171478`.

Rejected attempts exposed and corrected four protocol defects: incompatible decision
durability, a state/proposal receipt race, wall-clock reversal in a field requiring
monotonic time, and asynchronous ROS shutdown during a live callback. A gateway-
verified state stream, monotonic identity clock, compatible durable command contract,
and bounded process-owned shutdown close these defects without relaxing the audit.

## Gate 5 — measured reach and contact push — passed

- The arm closed its generated state -> proposal -> decision -> acknowledgement ->
  measured-outcome lineage and settled all six revolute joints within `0.0086508 rad`
  of the frozen target, below the `0.012 rad` bound.
- Independent raw `Pose_V` frame composition places the end effector within
  `0.0049231 m` and `0.0126700 rad` of the preregistered world-frame pose, below
  the `0.02 m` and `0.03 rad` bounds. All measured joint speed and effort channels
  remain inside the SDF limits.
- The mobile body moves the free object from `x=0.62 m` to `x=1.1574856 m`, a
  `0.5374856 m` displacement. Final lateral error, height, and tilt all remain inside
  the frozen goal region, and independently measured ground-truth speed is zero after
  the stop outcome.
- Both raw Gazebo Contacts and the bridged typed contact stream identify exactly
  `mobile_manipulator::mobile_base::base_collision` against
  `push_object::body::collision`; 52 contact messages precede completion.
- Three exact task lineages are proven: one arm reach command and mobile drive/stop
  commands. No direct state mutation, prerecorded trace, transport bypass, authority
  escalation, runtime node error, or leaked process is accepted.
- Gates 1–6 all refer to the same canonical image
  `sha256:d50d93a16542ae18b6f967ef1ed5b637ec720424b30a82e5ff4f0f003543cac0`.
  Gate 5 evidence identity is
  `3ffde47d9f7da341c30f8428e1ab714685b9254b2abbe97f34b3b3f436315bf4`.

Rejected diagnostics were preserved as engineering findings rather than successes:
wheel odometry initially diverged from world pose, unsupported custom pose topics did
not exist, wheel axes caused lateral and then sign-reversed motion, unpaced simulation
made closed-loop latency meaningless, and one-shot bridge startup raced late wrist
subscriptions. Ground-truth SceneBroadcaster measurement, corrected cylinder axes,
real-time pacing, and bridge readiness close those defects without relaxing any task
threshold.

## Gate 6 — independent physical audit — passed

- An engine-independent SDF forward-kinematics oracle derives the arm chain from
  declared link translations, joint types, local axes, and time-aligned measured joint
  coordinates. Against the raw named Gazebo pose at the identical simulator timestamp,
  position discrepancy is `7.99e-7 m` and orientation discrepancy is `1.06e-6 rad`.
- The mobile audit uses 992 raw object-contact samples. The reconstructed object
  displacement is `0.5374859 m`; terminal object
  speed is zero.
- Raw point wrenches satisfy action–reaction with exactly `0 N` residual. All contact
  normals align with positive X by at least `0.9999999999999987`; maximum engine depth
  is `8.37e-5 m`, and an independent oriented-box support calculation reconstructs
  only `7.65e-5 m` penetration, both below `2e-4 m`.
- Fine trapezoidal reconstruction yields `13.6063 N s` positive-X contact impulse and
  `2.41865 J` positive contact work; endpoint work residual is `0.02125 J` below
  `0.03 J`, and acceleration-prefix momentum residual is `0.21103 N s` below `0.25 N s`.
- Coarse (`stride 4`) -> medium (`stride 2`) -> fine (`stride 1`) impulse and work
  estimates both converge toward the fine reconstruction. Oracle mass, friction,
  gravity, collision sizes, and arm geometry are read back from SDF and checked against
  the frozen contract; no repository-owned integrator or direct mutation is present.
- Gate 6 evidence identity is
  `ff51e28cc1c8202ee8f40c0d7701246c7d8d8798a8bf5d7fe1a6a58379078a59`.

The common-image refresh rejected one volatile-outcome run in which the gateway saw a
mobile outcome but the reasoner missed it. Outcome publishers and all lifecycle/task
subscribers now use compatible transient-local durability; all 80 Gate 4 lifecycles
and Gates 1–6 pass again on the same candidate image.

## Gate 7 — time refinement and representation transforms — passed

- Four preregistered executions—two nominal repeats, a 0.5 ms half-step run, and a
  2.0 s delayed launch—complete both tasks on the same canonical image as Gates 1–6.
- The nominal repeats differ by only `0.0001030 rad` in the final arm vector and
  `0.0148274 m` in object X, below the frozen `0.006 rad` and `0.03 m` bounds.
- Halving the fixed step from 1 ms to 0.5 ms changes the arm vector by
  `0.0002767 rad` and object X by `0.0228326 m`. Raw maximum contact depth strictly
  improves from `8.37241e-5 m` to `2.49928e-5 m`; neither preregistered penetration
  indicator regresses beyond the 5 µm numerical slack.
- Delaying launch by 2.0 s changes the arm vector by only `1.75e-5 rad` and object X
  by `0.0159368 m`. Task names, proposal vectors, required contact pair, lineage cycle
  sets, and false physical authority remain exact across all four executions.
- Hash-joined lineages reconstruct identically after reverse order, SHA-256 sorting,
  and event-group interleaving. Adding exactly `10^15 ns` to every recorded simulator
  timestamp preserves every integer duration and pairwise order relation exactly.
- Gate 7 evidence identity is
  `329b2d7c0a39daccbb233fc2ebfe96f14228af24474bda085b049c1a8549036d`.

## Gate 8 — safety and fault containment — passed

- Eighteen isolated live executions cover both embodiments: two shadow runs, ten
  semantic-fault runs, and six actual process-fault runs.
- Shadow mode accepts a valid generated proposal but publishes only a typed hold;
  both bodies record zero non-hold decisions and zero Gazebo primitive dispatches.
- Malformed channel shape, nonfinite values, expired identity, duplicate counters,
  and out-of-envelope values each latch the expected typed refusal on both bodies.
- Process evidence records actual process-group termination of `ros_gz_bridge`,
  SIGSTOP of the Gazebo server, and termination of the Gazebo server. Each removes
  the measured state stream, trips the frozen 750 ms watchdog, and latches typed hold.
- Every case delivers the exact hold decision to the actuator adapter. Later valid
  command attempts are exercised after every non-shadow fault; post-latch non-hold
  decisions and primitive dispatches are both exactly zero. All runtime node logs
  remain empty, every process group cleans up, and authority remains false.
- Gate 8 evidence identity is
  `1393ae45b7dfed60350487931cdf564f10ec4b26d5ca37dd1ee073a5c8f2d0a5`.

## Gate 9 — actual reset and cross-identity isolation — passed

- Both bodies first execute a valid epoch-1 command through the real bridge. The arm
  changes by `0.3000350 rad`; the mobile base moves `0.3412302 m`.
- Gazebo's `/world/<name>/control` service executes `reset { all: true }` twice and
  returns `data: true`. The arm returns within `6.63e-6 rad` of its initial joints;
  mobile-base and free-object reset position errors are zero at recorded precision.
- The pre-reset bridge is retired after simulator time rewinds and a fresh bridge,
  session, and epoch are established. Epoch 1 and epoch 2 accept 262 measured states
  total, with completely disjoint SHA-256 state receipts.
- Each body rejects stale-epoch, wrong-session, and cross-embodiment state and proposal
  attacks with the exact expected identity fault. All twelve attacks are refused,
  produce zero decisions and zero primitive dispatches, while a valid epoch-2 proposal
  still crosses the gateway and reaches Gazebo afterward.
- Gate 9 evidence identity is
  `5e7666e85d81bf3496c6f03f6bd167c42f1383958cb1cbc295b374788bd18155`.

## Gate 10 — packaging and regression — passed

- A source-read-only ROS workspace build succeeds into fresh `/tmp` build and install
  roots. The canonical and no-cache clean images contain byte-identical source and
  installed copies of all three Round 630 bridge modules.
- A no-cache reconstruction from the digest-pinned ROS base and Round 629 context
  succeeds as image `sha256:75a56d2b214c7e52489b9b1fb5252e17dea6a9260a44ded4af52ef4106e98ae8`.
  The canonical evidence image remains unchanged at
  `sha256:d50d93a16542ae18b6f967ef1ed5b637ec720424b30a82e5ff4f0f003543cac0`.
- A fresh MSVC Release tree builds 365 projects under the repository's strict
  warning-as-error rules with zero compiler warnings and zero errors. The fresh host
  installation contains the Gazebo workspace, contracts, eleven audit harnesses, and
  ten authoritative evidence files.
- Round 624 remains green at 8/8 gateway groups, Round 628 remains green at 6/6
  tests, and the Round 629 seal remains green over 9 evidence families and 83
  evidence sub-gates.
- The complete registered regression passes **393/393 with zero failures in 859.66
  seconds**. The independent Gate 10 evidence identity is
  `ac30d097297a328790306231d7e37b553413179445312dcc64066da12cd2f6b8`.

All ten preregistered gates therefore pass. Evidence-gated scoring moves cross-robot
embodiment adapters 96% -> 97%, simulator/hardware integration 78% -> 86%, and
independent safety supervision 72% -> 78%. Overall completion moves **91.62% ->
92.37%**. Actual training remains 2%, and this virtual result does not authorize
physical execution or prove HIL, fieldbus, real drivers, real robots, hard real time,
electrical independence, or safety certification.
