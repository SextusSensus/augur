"""GPU-batched simulation for twin_train.py (--sim gpu): MuJoCo Warp steps hundreds of copies of the twin's sim at once.

The model is twin_train.build_sim's own (the same MJCF, gains, contacts and objects; MuJoCo Warp collides its convex
meshes, boxes, cylinders and the plane itself, so no simplified collision model). Each control step runs SUBSTEPS
physics steps and the kinematics on the GPU as one captured CUDA graph. Everything after it stays on the GPU too
(2026-11-24): observations, contacts, rewards, the task logic, terminations, unstable worlds, resets and object
placement are torch operations on zero-copy views of MuJoCo Warp's arrays, mirroring twin_train.TwinEnv line for line
(that class stays the reference and the CPU fallback). The reference and the object tables go to the device once.
Per step one small read crosses to the host: three counts (worlds to reset, unstable worlds, worlds with an object or
a rack floor due), which decide whether episodes are drawn and whether MuJoCo Warp's reset (a captured graph too) and
the kinematics run. The episodes of the worlds that reset are drawn on the host (twin_train.sample_episode / dr_sample,
the CPU env's own functions; without --randomize the same draws in the same order as the numpy env, with it the obs
noise comes from a torch generator, so the episode sequence differs) and written in one batched upload; only
those rows travel. Object placement is computed in float64 and written in float32, as the numpy env did.

step(..., as_torch=True) and reset(..., as_torch=True) return torch tensors on the env's device (twin_train.train_rl
keeps its rollouts there); by default they return numpy, converted once at the end (evaluation, sim_gap, the tests).

Inactive worlds (evaluation padding) keep stepping with their last targets; no caller reuses one without a reset.
Bitwise determinism is not claimed on CUDA (contacts are appended with atomics); on Warp's CPU device runs repeat.
Differences from the CPU env, all small and listed in metrics.json: MuJoCo Warp's solver and collision code are its own
(measured against the CPU sim by twin_train.sim_gap); an object waits until no hand keypoint is within its size of
its grasp point (the CPU env asks MuJoCo for penetrating contacts); a world that goes unstable (non-finite or runaway
state) is reset to the demo and its episode ends, as on the CPU; rewards and the task logic run in float32 (the CPU env
and this env before 2026-11-24: float64 on the host). Needs warp-lang and mujoco-warp (the sim GPU venv,
AUGUR_PYTHON_SIM_GPU). The interface is twin_train.VecEnv's: n, config, reset, step, close (plus t, overflow).

randomize (twin_train --randomize): the episodes a world draws itself get twin_train.dr_sample's draw, as TwinEnv's do:
the model fields twin_train.DR_FIELDS are held per world (MuJoCo Warp's batched model fields, put_model batch_sizes;
written in place, so a captured CUDA graph stays valid), the object's start offset is applied where it appears, and
the observations of a drawn episode are noisy (torch's generator on the device, seeded from the env's seed).
A world reset to a given spec is nominal.
"""
from __future__ import annotations

import contextlib
import math
from types import SimpleNamespace

import numpy as np

import twin_train as tt

# Demo-state starts (DemoStart, Bauza et al. 2024, arXiv 2409.06613): a held state's per-world episode fields, kept and
# restored with its qpos, qvel, mocap and ctrl (GpuVecEnv.capture_demo, _reset_rows)
DEMO_FIELDS = ("_t", "end", "inst", "a_prev", "plan", "placed", "dropped", "rack_on", "grip", "pick_on", "centre", "floor",
               "half", "drop_z", "start_z", "start_pos", "rack_at", "obj_off", "drawn")
# Telemetry (GpuVecEnv.telemetry, twin_train's curve.json): an episode's start kind, its end and outcome; the reward's
# terms; the steps per phase and the applied targets' gap to the reference there; the failure-mode steps (self-collision,
# an arm target step over the snap limit, the same beyond the reference's own step, a palm turning FAST_PALM_DEG in one
# 25 Hz step: about 90 deg in 0.1 s). The ends are not exclusive (time and drop overlap with terminate off, drop and
# unstable can); upright: placed and upright; drop_* and lost_*: by the phase at the end (with terminate on, as in
# training, the drop's or the loss's own step; lost_none: before its object appeared); drop_hold_q1..q4: a drop while
# holding by its quarter of the grasp-to-release time (q1 the lift, q4 the lowering). A demo start begins held: its
# success is success given a held start.
TEL_KINDS = ("track", "primitive", "chain", "demo")
TEL_ENDS = ("ended", "time", "drop", "lost", "unstable", "grasped", "placed", "upright", "success",
            "drop_reach", "drop_hold", "drop_place", "lost_none", "lost_reach", "lost_hold", "lost_place",
            "drop_hold_q1", "drop_hold_q2", "drop_hold_q3", "drop_hold_q4")
TEL_TERMS = ("track", "palm", "video", "reach", "hold", "carry", "place", "drop", "penalty")
TEL_PHASES = ("none", "reach", "hold", "place")  # none: no object in play
TEL_SAFETY = ("self_collision", "target_snap", "policy_snap", "fast_palm")
FAST_PALM_DEG = 36.0
SURVIVE_STEPS = 20  # capture_demo's own continuation share: still held this many steps after a kept state
NCON_PER_WORLD = 320
NJ_PER_WORLD = 4 * NCON_PER_WORLD + 64  # pyramidal cone, condim 3: 4 rows per contact, plus joint limits. contacts and constraint rows per world (hands on objects and the body); 480 rows overflowed and crashed run 7c4910ef (Warp CUDA error 719)
# Plus per object slot: a parked object rests on the floor with 3 contacts of condim 4 (6 rows each, 18 rows) on CPU
# MuJoCo; several joined runs bring every run's objects into every world, so the pools grow with them (2026-11-23).
NCON_PER_SLOT, NJ_PER_SLOT = 4, 24


_SCATTER = None


def _scatter_rows():
    """A Warp kernel (made once): dst[rows[r], c] = src[r, c] on float32 rows, the --randomize model-field upload."""
    global _SCATTER
    if _SCATTER is None:
        import warp as wp

        @wp.kernel
        def scatter(src: wp.array2d(dtype=wp.float32), rows: wp.array(dtype=wp.int32), dst: wp.array2d(dtype=wp.float32)):
            r, c = wp.tid()
            dst[rows[r], c] = src[r, c]
        _SCATTER = scatter
    return _SCATTER


class GpuVecEnv:
    torch_step = True  # step / reset(as_torch=True): twin_train.train_rl keeps its rollouts on the device

    def __init__(self, sim, ref, n: int, seed: int, device: str = "cuda:0", randomize: bool = False):
        import mujoco
        import mujoco_warp as mjw
        import torch
        import warp as wp

        wp.config.quiet = True
        self.wp, self.mjw, self.mj, self.torch, self.sim, self.ref, self.n, self.device = wp, mjw, mujoco, torch, sim, ref, n, device
        m = sim.m
        self.randomize = randomize
        with wp.ScopedDevice(device):
            self.m = mjw.put_model(m, batch_sizes={k: n for k in tt.DR_FIELDS} if randomize else None)
            self.nconmax = NCON_PER_WORLD + NCON_PER_SLOT * len(sim.slots)
            self.njmax = NJ_PER_WORLD + NJ_PER_SLOT * len(sim.slots)
            self.d = mjw.make_data(m, nworld=n, nconmax=self.nconmax, njmax=self.njmax)
        self.cuda = wp.get_device(device).is_cuda
        dev = self.tdev = wp.device_to_torch(device)
        # torch runs on Warp's stream for this device (the graph's), handed over to and from the caller's stream
        self.stream = wp.stream_to_torch(wp.get_stream(device)) if self.cuda else None
        self.graph = self.reset_graph = None
        self.rng = np.random.default_rng(seed)
        self.gen = torch.Generator(device=dev)
        self.gen.manual_seed(int(seed))
        self.mix, self.terminate = {"primitive": 0.7, "chain": 0.0}, True
        helper = tt.TwinEnv(sim, ref, seed)  # the CPU env's episode lists: training windows clear of held-out steps
        self.track_starts, self.primitives, self.chains, self.synth = helper.track_starts, helper.primitives, helper.chains, helper.synth
        # --randomize: the nominal model fields (host; a reset world's row is drawn from them and uploaded with it)
        self.nominal = {k: getattr(m, k).copy() for k in tt.DR_FIELDS} if randomize else None
        T = lambda x, dtype=torch.float32: torch.as_tensor(np.asarray(x), dtype=dtype, device=dev)  # noqa: E731
        D = lambda x: T(x, torch.float64)  # noqa: E731  object placement: float64, as the numpy env placed them (then float32)
        L = lambda x: T(x, torch.long)  # noqa: E731
        B = lambda x: T(x, torch.bool)  # noqa: E731
        self.T = T
        # host tables (sim_gap reads them) and their device copies
        self.slot_body = np.array([s["body"] for s in sim.slots], int) if sim.slots else np.zeros(0, int)
        self.inst_slot = np.array([i["slot"] for i in ref.instances] + [-2], int)  # [-1]: no instance in play
        slot_of_geom = np.full(m.ngeom, -1)
        for i, s in enumerate(sim.slots):
            slot_of_geom[s["geoms"]] = i
        # slots and instances, each with one zero row at the end (index len): what a world without one indexes, masked
        ns, ni = len(sim.slots), len(ref.instances)
        sl = sim.slots + [None]
        get = lambda s, f, z: f(s) if s is not None else z  # noqa: E731
        self.S = SimpleNamespace(
            body=L([get(s, lambda s: s["body"], 0) for s in sl]), qadr=L([get(s, lambda s: s["qadr"], 0) for s in sl]),
            dadr=L([get(s, lambda s: s["dadr"], 0) for s in sl]), reach=D([get(s, lambda s: s["reach_off"], 0.0) for s in sl]),
            size=D([get(s, lambda s: (s.get("size_m") or [0.1])[0] / 2, 0.0) for s in sl]),
            grasp=D([get(s, lambda s: np.asarray(s["grasp_local"], float), np.zeros(3)) for s in sl]),
            # tt.OBJECT_REST: the grasp point from the body origin at rest, the rest rotation (w, x, y, z), the up axis
            grasp_w=D([get(s, lambda s: np.asarray(s["grasp_w"], float), np.zeros(3)) for s in sl]),
            rest=D([get(s, lambda s: np.asarray(s["rest"], float), np.array([1.0, 0.0, 0.0, 0.0])) for s in sl]),
            up=T([get(s, lambda s: np.asarray(s["up"], float), np.array([0.0, 0.0, 1.0])) for s in sl]),
            bottom=D([get(s, lambda s: s["bottom"], 0.0) for s in sl]), rack=T([get(s, lambda s: np.asarray(s["rack"], float)[:2], np.zeros(2)) for s in sl]),
            m_pick=L([get(s, lambda s: s["mocap"]["pick"], 0) for s in sl]), m_target=L([get(s, lambda s: s["mocap"]["target"], 0) for s in sl]),
            m_place=L([get(s, lambda s: s["mocap"]["place"], 0) for s in sl]))
        rows = []
        for inst in ref.instances:  # what TwinEnv._appear computes per placement, but the start offset
            s = sim.slots[inst["slot"]]
            rot_p = tt._yaw(math.atan2(inst["u_place"][1], inst["u_place"][0]))
            centre = inst["place"] + rot_p @ [s["reach_off"], 0, 0]
            floor = inst["place"][2] - s["bottom"] - tt.RACK_GAP_M
            rows.append(dict(slot=inst["slot"], side=inst["side"], kg=inst["kg"], kr=inst["kr"], appear=inst.get("show", inst["appear"]), hold=np.asarray(inst["hold"], float), pan=inst["kind"] == "pan",
                             pick=np.asarray(inst["pick"], float), yaw0=math.atan2(inst["u_pick"][1], inst["u_pick"][0]) if s["reach_off"] else 0.0,
                             centre=[centre[0], centre[1], floor + 0.1], floor=floor, rack_at=[centre[0], centre[1], floor],
                             drop_z=min(inst["pick"][2] - s["bottom"], floor) - tt.DROP_M, pick_top=inst["pick"][2] - s["bottom"],
                             counter_z=inst.get("counter_z", 0.0), has_counter=inst.get("counter_z") is not None))
        rows.append(dict(slot=ns, side=-9, kg=0, kr=0, appear=0, hold=np.zeros(3), pan=False, pick=np.zeros(3), yaw0=0.0, centre=np.zeros(3), floor=0.0,
                         rack_at=np.zeros(3), drop_z=0.0, pick_top=0.0, counter_z=0.0, has_counter=False))
        col = lambda k: [r[k] for r in rows]  # noqa: E731
        self.I = SimpleNamespace(slot=L(col("slot")), side=L(col("side")), kg=L(col("kg")), kr=L(col("kr")), appear=L(col("appear")), hold=T(col("hold")),
                                 pan=B(col("pan")), pick=D(col("pick")), yaw0=D(col("yaw0")), centre=T(col("centre")), floor=T(col("floor")),
                                 rack_at=T(col("rack_at")), drop_z=T(col("drop_z")), pick_top=D(col("pick_top")),
                                 counter_z=D(col("counter_z")), has_counter=B(col("has_counter")))
        self.m_counter = torch.full((n,), int(sim.counter), dtype=torch.long, device=dev)
        self.ninst = ni
        self.slot_of_geom_t = L(np.append(slot_of_geom, -1))  # [-1]: a geom id out of range reads "no slot"
        self.robot_geom, self.hand_side = B(np.append(sim.robot_geom, False)), L(np.append(sim.hand_side, -1))
        self.thumb = B(np.append(sim.thumb, False))
        self.qadr, self.dadr, self.act = L(sim.qadr), L(sim.dadr), L(sim.act)
        self.kp_body, self.kp_local, self.wrist, self.palm_local = L(sim.kp_body), T(sim.kp_local), L(sim.wrist), T(sim.palm_local)
        self.lo, self.hi = T(sim.lo), T(sim.hi)
        self.future, self.grasp_k = L(tt.FUTURE), L(tt.GRASP)
        self.ar = torch.arange(n, device=dev)
        # the reference, once
        video = ref.lens is not None and ref.w_vid is not None
        lk = getattr(ref, "lens_k", None)
        self.R = SimpleNamespace(
            q=T(ref.q), kp=T(ref.kp), seen=B(ref.seen), last=L(ref.last), waxes=T(ref.waxes), flagged=B(ref.flagged),
            track_w=T(ref.track_w), scored=B(ref.scored), has_axes=B(ref.has_axes), w_vid=ref.w_vid,
            lens=(T(ref.lens[0]), T(ref.lens[1])) if video else None, lens_k=T(lk) if video and lk is not None else None,
            lens_d=T(ref.lens_d) if video and lk is not None else None,
            **({k: T(getattr(ref, k)) for k in ("cam_A", "cam_b", "cam_off", "uv", "uvc", "uvc_rw", "hand_px") if hasattr(ref, k)} if video else {}))
        # a reset world's rows: the robot at qpos0 with every object parked, every mocap away (the sink drawn)
        qpos0 = np.array(m.qpos0, float)
        for s in sim.slots:
            qpos0[s["qadr"]:s["qadr"] + 7] = [*s["park"], 1, 0, 0, 0]
        self.qpos_park, self.qpos0 = T(qpos0), T(m.qpos0)
        mocap = np.tile([-5.0, 0.0, -2.0], (m.nmocap, 1))
        if ref.layout.get("sink") is not None:
            mocap[sim.sink] = [*ref.layout["sink"][:2], ref.layout["work_z"]]
        self.mocap_base = T(mocap)
        # the device state: zero-copy views of MuJoCo Warp's arrays
        d = self.d
        V = wp.to_torch
        self.qpos, self.qvel, self.xpos, self.xmat = V(d.qpos), V(d.qvel), V(d.xpos), V(d.xmat)
        self.mocap, self.ctrl_d = V(d.mocap_pos), V(d.ctrl)
        self.c_geom, self.c_world, self.nacon, self.nefc = V(d.contact.geom), V(d.contact.worldid), V(d.nacon), V(d.nefc)
        self.npool = d.contact.geom.shape[0]
        with self._on_stream():
            self.mocap[:] = T([-5.0, 0.0, -2.0])
        # per world episode state
        z = lambda dtype=torch.long, fill=0: torch.full((n,), fill, dtype=dtype, device=dev)  # noqa: E731
        self.ctrl = torch.zeros((n, m.nu), device=dev)
        self._t, self.end, self.inst = z(), z(), z(fill=-1)
        self.a_prev = torch.zeros((n, tt.NJ), device=dev)
        self.dropped, self.rack_on, self.grip, self.fresh = (z(torch.bool, False) for _ in range(4))  # fresh: reset since the last commit
        self.pick_on = z(torch.bool, False)  # the active object's pick support still out (TwinEnv._appear)
        self.plan = torch.full((n, 2), -1, dtype=torch.long, device=dev)
        self.placed = torch.zeros((n, 2), dtype=torch.bool, device=dev)
        self.centre, self.rack_at = (torch.zeros((n, 3), device=dev) for _ in range(2))
        self.floor, self.drop_z = (torch.zeros(n, device=dev) for _ in range(2))
        self.start_pos, self.start_z = torch.zeros((n, 3), dtype=torch.float64, device=dev), torch.zeros(n, dtype=torch.float64, device=dev)
        self.half = torch.zeros((n, 2), device=dev)
        self.obj_off, self.drawn = torch.zeros((n, 2, 3), dtype=torch.float64, device=dev), z(torch.bool, False)
        self._ovf = torch.zeros(2, dtype=torch.long, device=dev)  # contacts dropped, constraints full (steps)
        self.fresh_wp = wp.from_torch(self.fresh)  # the same memory (fresh is only ever changed in place)
        self.demo, self.demo_share, self.demo_used = None, 0.0, 0  # capture_demo's states, the share of drawn starts from them
        self.demo_world = self.demo_draws = self.demo_step = self._last_draws = None  # host: each state's world, the draws
        self.demo_row = z(torch.bool, False)  # started from a kept state at the last reset (kept out of that _appear)
        # telemetry, summed on the device and read once an iteration (telemetry()); nothing below feeds back into a step
        self.start_kind = z()  # TEL_KINDS index
        self.ep_grip, self.tel_fresh = z(torch.bool, False), z(torch.bool, True)  # gripped while holding; reset since a step
        self.arm_cols = torch.as_tensor(np.r_[0:7, tt.NS:tt.NS + 7], device=dev)
        self.finger_cols = torch.as_tensor(np.r_[7:tt.NS, tt.NS + 7:2 * tt.NS], device=dev)
        self.palm_prev = None
        self.tel_ep = torch.zeros((ni + 1, len(TEL_KINDS), len(TEL_ENDS)), dtype=torch.long, device=dev)  # row 0: no pick
        self.tel_terms = torch.zeros(len(TEL_TERMS), dtype=torch.float64, device=dev)
        self.tel_safety = torch.zeros(len(TEL_SAFETY), dtype=torch.long, device=dev)
        self.tel_steps = torch.zeros((), dtype=torch.long, device=dev)
        self.tel_phase = torch.zeros(len(TEL_PHASES), dtype=torch.long, device=dev)  # world-steps per phase
        self.tel_gap = torch.zeros((len(TEL_PHASES), 2), dtype=torch.float64, device=dev)  # |target - reference| (arm, fingers)

    # ---- streams and the host side ------------------------------------------------------------------------------
    @contextlib.contextmanager
    def _on_stream(self):
        """Warp's device and stream; on CUDA torch runs there too, after whatever the caller queued and before what it
        queues next."""
        if not self.cuda:
            with self.wp.ScopedDevice(self.device):
                yield
            return
        torch = self.torch
        caller = torch.cuda.current_stream(self.tdev)
        self.stream.wait_stream(caller)
        try:
            with self.wp.ScopedDevice(self.device), torch.cuda.stream(self.stream):
                yield
        finally:
            caller.wait_stream(self.stream)

    @property
    def t(self) -> np.ndarray:
        return self._t.cpu().numpy()

    @property
    def overflow(self) -> dict:
        a, b = self._ovf.tolist()
        return {"contacts_dropped_steps": int(a), "constraints_full_steps": int(b)}

    # ---- device state ------------------------------------------------------------------------------------------
    def _commit(self, fresh: bool):
        """After state rows were written: fresh worlds through MuJoCo Warp's reset (as the CPU env's mj_resetData: no warm
        start or other state carried over; their written qpos, qvel and mocap kept), then the kinematics."""
        if fresh:
            keep = [x.clone() for x in (self.qpos, self.qvel, self.mocap)]
            if self.cuda:  # captured once: reset_data builds its kernels on every call (~4 ms of Python at 512 worlds)
                if self.reset_graph is None:
                    with self.wp.ScopedCapture() as cap:
                        self.mjw.reset_data(self.m, self.d, reset=self.fresh_wp)
                    self.reset_graph = cap.graph
                self.wp.capture_launch(self.reset_graph)
            else:
                self.mjw.reset_data(self.m, self.d, reset=self.fresh_wp)
            for x, k in zip((self.qpos, self.qvel, self.mocap), keep):
                x.copy_(k)
            self.fresh.zero_()
        self.mjw.kinematics(self.m, self.d)

    def _physics(self):
        wp, mjw = self.wp, self.mjw
        self.ctrl_d.copy_(self.ctrl)

        def run():
            for _ in range(tt.SUBSTEPS):
                mjw.step(self.m, self.d)
            mjw.kinematics(self.m, self.d)  # positions of the new state, as the CPU env's mj_kinematics
        if self.cuda:
            if self.graph is None:
                with wp.ScopedCapture() as cap:
                    run()
                self.graph = cap.graph
            wp.capture_launch(self.graph)
        else:
            run()
        # MuJoCo Warp drops contacts past its pool: counted for provenance
        self._ovf += self.torch.stack([self.nacon[0] > self.npool, self.nefc.max() >= self.njmax]).long()

    # ---- the VecEnv interface ----------------------------------------------------------------------------------
    def config(self, mix, terminate):
        self.mix, self.terminate = mix, terminate

    def reset(self, specs=None, as_torch=False):
        torch = self.torch
        specs = specs or [None] * self.n
        with self._on_stream():
            self._reset_rows(self.ar, specs)
            self._appear(~self.demo_row, self.R.kp[self._t])  # a demo start's state is whole (and xpos is stale here)
            self._commit(True)
            out = self._observe(), self._t.clone()
        return out if as_torch else tuple(x.cpu().numpy() for x in out)

    def close(self):
        self.graph = self.reset_graph = None

    def _reset_rows(self, idx, specs):
        """Episode starts for worlds idx (device, ascending) from specs (host; None: drawn here, in idx order, as the
        numpy env drew them world by world): one upload of their rows, the state written on the device. The caller
        then runs _appear for them (their objects that appear at the start)."""
        torch, sim, ref, T, k = self.torch, self.sim, self.ref, self.T, len(specs)
        ints, draws, demo_rows, demo_pick = np.full((k, 4), -1, np.int64), [], [], []
        for r, spec in enumerate(specs):
            start, length, plan = spec if spec else tt.sample_episode(self, self.rng)
            ints[r, :2], ints[r, 2:2 + min(len(plan), 2)] = (start, length), list(plan)[:2]
            if spec is None and self.demo is not None and self.demo_share > 0 and self.rng.random() < self.demo_share:
                demo_rows.append(r)  # a demo-state start: a kept held state, under the draw it was held under
                demo_pick.append(int(self.rng.integers(len(self.demo_world))))
                if self.randomize and self.demo_draws is not None:
                    draws.append(self.demo_draws[self.demo_world[demo_pick[-1]]])
                    continue
            if self.randomize:  # a drawn episode gets a --randomize draw, a given spec the nominal model
                dr = None if spec else tt.dr_sample(sim, self.rng, self.nominal, bvh=False)  # bvh: the CPU sim's only
                fields = dr["model"] if dr else self.nominal
                draws.append(np.concatenate([[dr is not None], np.ravel(dr["object"] if dr else np.zeros((2, 3)))]
                                            + [np.ravel(fields[f]) for f in tt.DR_FIELDS]))
        x = torch.as_tensor(ints, device=self.tdev)
        start = x[:, 0]
        q0 = self.R.q[start]
        rows = self.qpos_park.expand(k, -1).clone()
        rows[:, self.qadr] = q0
        self.qpos[idx] = rows
        self.qvel[idx] = 0.0
        self.ctrl[idx[:, None], self.act] = q0
        self.mocap[idx] = self.mocap_base
        self._t[idx], self.end[idx] = start, torch.minimum(start + x[:, 1], self.R.last[start])  # never past its run's end
        self.a_prev[idx] = q0
        self.plan[idx] = x[:, 2:]
        self.placed[idx], self.inst[idx] = False, -1
        for f in (self.dropped, self.rack_on, self.grip, self.pick_on):
            f[idx] = False
        self.fresh[idx] = True
        self.demo_row[idx] = False
        if demo_rows:  # demo-state starts: the kept state written over the drawn start (its draw's model row below)
            rows = idx[torch.as_tensor(demo_rows, device=self.tdev)]
            pick = torch.as_tensor(demo_pick, device=self.tdev)
            for f in ("qpos", "qvel", "mocap", "ctrl", *DEMO_FIELDS):
                getattr(self, f)[rows] = getattr(self.demo, f)[pick]
            self.demo_row[rows] = True
            self.demo_used += len(demo_rows)
        kind = torch.where(x[:, 2] < 0, 0, torch.where(x[:, 3] >= 0, 2, 1))  # no pick: a tracking window; two: a chain
        self.start_kind[idx] = torch.where(self.demo_row[idx], 3, kind)
        self.ep_grip[idx], self.tel_fresh[idx] = self.demo_row[idx] & self.grip[idx], True  # a demo start: held from its start
        if self.randomize:  # the model rows in place (one kernel per field; a captured graph keeps its pointers)
            wp = self.wp
            y = T(np.array(draws), torch.float64)
            self.drawn[idx], self.obj_off[idx] = y[:, 0] > 0, y[:, 1:7].reshape(k, 2, 3)
            rows_w, col = wp.from_torch(idx.to(torch.int32)), 7
            for f in tt.DR_FIELDS:
                arr, width = getattr(self.m, f), self.nominal[f].size
                flat = wp.array(ptr=arr.ptr, dtype=wp.float32, shape=(self.n, width), device=self.device)  # the same memory
                src = wp.from_torch(y[:, col:col + width].float().contiguous())
                wp.launch(_scatter_rows(), dim=(k, width), inputs=[src, rows_w], outputs=[flat], device=self.device)
                col += width
            self._last_draws = np.array(draws)  # these rows' draws, in idx order (capture_demo keeps its own)

    def capture_demo(self, every: int = 5, cap: int = 20000, max_steps: int = 2000) -> dict:
        """Demo-state starts: the reference replayed (its next step as the target, closed loop) over drawn primitive
        episodes in every world (--randomize draws where on); every `every` steps of a world that holds its object
        (gripped, not dropped, from the grasp to the end of the release, RELEASE_STEPS past it) its whole state is kept,
        at most `cap` of them (a random subset; cap 0: none, the replay's telemetry alone). _reset_rows then starts a
        share (demo_share) of the drawn training episodes from a random one. The worlds are mid-episode after it: reset()
        before use. -> stats, with the replay's own telemetry (replay_telemetry: training's baseline in its units)."""
        torch = self.torch
        mix, term, share = self.mix, self.terminate, self.demo_share
        self.config({"primitive": 1.0, "chain": 0.0}, True)
        self.demo_share = 0.0  # its own episodes start as drawn
        keep = {f: [] for f in ("qpos", "qvel", "mocap", "ctrl", *DEMO_FIELDS, "world", "step")}
        with self._on_stream():
            self._reset_rows(self.ar, [None] * self.n)
            draws = self._last_draws  # world w's draw is row w (idx = every world, in order)
            self._appear(torch.ones(self.n, dtype=torch.bool, device=self.tdev), self.R.kp[self._t])
            self._commit(True)
        ended = torch.zeros(self.n, dtype=torch.bool, device=self.tdev)
        held = torch.zeros(self.n, dtype=torch.bool, device=self.tdev)
        hist = []  # per step: each world still holding (gripped, not dropped, not ended): the capture's own continuation
        for step in range(max_steps):
            with self._on_stream():
                act = self.R.q[torch.minimum(self._t + 1, self.R.last[self._t])]
            _, _, done, _, _ = self.step(act, active=~ended, auto=False, as_torch=True)
            with self._on_stream():
                pid = torch.where(self.inst >= 0, self.inst, self.ninst)
                kg, kr = self.I.kg[pid], self.I.kr[pid]
                ok = ~ended & ~done & (self.inst >= 0) & self.grip & ~self.dropped & (self._t >= kg) \
                    & (self._t <= kr + tt.RELEASE_STEPS) & ((self._t - kg) % every == 0)
                idx = ok.nonzero().squeeze(1)
                if cap and len(idx):
                    for f in ("qpos", "qvel", "mocap", "ctrl", *DEMO_FIELDS):
                        keep[f].append(getattr(self, f)[idx].clone())
                    keep["world"].append(idx.clone())
                    keep["step"].append(torch.full_like(idx, step))
                held |= ok
                ended |= done
                hist.append(~ended & self.grip & ~self.dropped)
                if bool(ended.all()):
                    break
        self.config(mix, term)
        self.demo_share = share
        self._ovf.zero_()  # the capture's steps are not training's
        replay = self.telemetry()  # nor its episodes: the reference replayed under these draws, training's baseline
        n = sum(len(x) for x in keep["qpos"])
        if not n:
            self.demo = None
            return {"snapshots": 0, "episodes": self.n, "held_episodes": 0, "every_steps": every, "per_instance": {},
                    "replay_telemetry": replay}
        demo = {f: torch.cat(x) for f, x in keep.items()}
        if n > cap:
            sel = torch.randperm(n, generator=self.gen, device=self.tdev)[:cap]
            demo = {f: x[sel] for f, x in demo.items()}
        hist = torch.stack(hist)  # (steps, worlds)
        later = demo["step"] + SURVIVE_STEPS
        seen = later < len(hist)
        cont = hist[later.clamp(max=len(hist) - 1), demo["world"]] & seen
        self.demo_world, self.demo_step = demo.pop("world").cpu().numpy(), demo.pop("step").cpu().numpy()
        self.demo_draws = draws
        self.demo = SimpleNamespace(**demo)
        self.demo_held_later = cont.cpu().numpy()  # the capture's own: still held SURVIVE_STEPS later (where it ran that long)
        inst, cnt = torch.unique(self.demo.inst, return_counts=True)
        return {"snapshots": int(len(self.demo.qpos)), "taken": int(n), "episodes": self.n, "held_episodes": int(held.sum()),
                "every_steps": every, "per_instance": {int(i): int(c) for i, c in zip(inst.tolist(), cnt.tolist())},
                "held_later_share": round(float(self.demo_held_later[seen.cpu().numpy()].mean()) if bool(seen.any()) else 0.0, 3),
                "held_later_steps": SURVIVE_STEPS, "replay_telemetry": replay}

    def telemetry(self) -> dict:
        """The sums since the last call (one host read), then zeroed; a world-step that went unstable is left out of the
        means (its numbers are not finite). Per world-step means of the reward's terms (TEL_TERMS); the failure-mode
        steps per 1000 world-steps (TEL_SAFETY); per phase (TEL_PHASES) its world-steps and the applied targets' mean
        |target - reference| (rad, arm and finger joints): the policy's own deviation from a replay; the episodes that
        ended (TEL_ENDS) per start kind, and per pick for primitive and demo starts (a chain's first pick is never
        counted: chains are in by_kind only): how each ended (time, drop, lost: the palm off the reference past TERM_M,
        unstable) and how far it got (grasped while holding, placed, upright, success)."""
        with self._on_stream():
            # copies: on Warp's CPU device .cpu().numpy() is a view, which the zeroing below would clear
            ep, terms, safety, ph, gap = [x.cpu().numpy().copy() for x in (self.tel_ep, self.tel_terms, self.tel_safety, self.tel_phase, self.tel_gap)]
            steps = int(self.tel_steps)
            for x in (self.tel_ep, self.tel_terms, self.tel_safety, self.tel_phase, self.tel_gap, self.tel_steps):
                x.zero_()
        n = max(steps, 1)
        out = {"world_steps": steps, "reward_terms": {k: round(float(v) / n, 5) for k, v in zip(TEL_TERMS, terms)},
               "safety_per_1k_steps": {k: round(1000.0 * float(v) / n, 3) for k, v in zip(TEL_SAFETY, safety)},
               "by_phase": {k: {"steps": int(ph[i]), "policy_gap_rad": {"arm": round(float(gap[i, 0] / ph[i]), 4),
                                                                        "finger": round(float(gap[i, 1] / ph[i]), 4)} if ph[i] else None}
                            for i, k in enumerate(TEL_PHASES)},
               "by_kind": {k: dict(zip(TEL_ENDS, ep[:, i].sum(0).tolist())) for i, k in enumerate(TEL_KINDS) if ep[:, i, 0].sum()},
               "by_pick": {}}
        for r in range(1, ep.shape[0]):
            prim, demo = ep[r, 1], ep[r, 3]
            if prim[0] or demo[0]:
                out["by_pick"][str(r - 1)] = {"primitive": dict(zip(TEL_ENDS, prim.tolist())), "demo": dict(zip(TEL_ENDS, demo.tolist()))}
        return out

    def _set_mocap(self, which, mask, val):
        cur = self.mocap[self.ar, which]
        self.mocap[self.ar, which] = self.torch.where(mask[:, None], val, cur)

    def _appear(self, mask, kp):
        """twin_train.TwinEnv._appear for the worlds in mask, batched; the hand-in-the-way test is kinematic (keypoints
        near the object)."""
        torch, S, I = self.torch, self.S, self.I
        w = torch.where
        zero = torch.zeros(self.n, dtype=torch.float64, device=self.tdev)
        kp = kp.double()
        for k in range(2):
            pid = self.plan[:, k]
            pc = w(pid >= 0, pid, self.ninst)
            cand = mask & (pid >= 0) & ~self.placed[:, k] & (I.appear[pc] <= self._t)
            slot = I.slot[pc]
            pick, yaw = I.pick[pc], I.yaw0[pc]
            if self.randomize:  # --randomize: this episode's start offset (x, y, yaw)
                off = self.obj_off[:, k]
                pick = pick + w(self.drawn[:, None], torch.stack([off[:, 0], off[:, 1], zero], 1), 0.0)
                yaw = yaw + w(self.drawn, off[:, 2], 0.0)
            c, s = torch.cos(yaw), torch.sin(yaw)
            g = S.grasp_w[slot]
            body = pick - torch.stack([c * g[:, 0] - s * g[:, 1], s * g[:, 0] + c * g[:, 1], g[:, 2]], 1)
            near = (kp - pick[:, None]).norm(dim=2).min(1).values < S.size[slot] + 0.01
            go = cand & ~((self._t < I.kg[pc] - 2) & near)  # a hand is where the object goes: try again next step
            reach = S.reach[slot]
            cols = S.qadr[slot][:, None] + torch.arange(7, device=self.tdev)
            r, hc, hs = S.rest[slot], torch.cos(yaw / 2), torch.sin(yaw / 2)  # the yaw on top of its rest rotation (tt._yaw_rest)
            val = torch.cat([body, torch.stack([hc * r[:, 0] - hs * r[:, 3], hc * r[:, 1] - hs * r[:, 2],
                                                hc * r[:, 2] + hs * r[:, 1], hc * r[:, 3] + hs * r[:, 0]], 1)], 1)
            self.qpos.scatter_(1, cols, w(go[:, None], val.float(), self.qpos.gather(1, cols)))
            cols = S.dadr[slot][:, None] + torch.arange(6, device=self.tdev)
            self.qvel.scatter_(1, cols, w(go[:, None], 0.0, self.qvel.gather(1, cols)))
            self._set_mocap(S.m_pick[slot], go, torch.stack([pick[:, 0] + reach * c, pick[:, 1] + reach * s, pick[:, 2] - S.bottom[slot]], 1).float())
            self._set_mocap(S.m_target[slot], go, I.rack_at[pc])
            self._set_mocap(self.m_counter, go & I.has_counter[pc], torch.stack([pick[:, 0], pick[:, 1], I.counter_z[pc]], 1).float())
            self.pick_on |= go
            self.inst = w(go, pid, self.inst)
            self.placed[:, k] |= go
            self.grip &= ~go
            self.ep_grip &= ~go  # telemetry: grasped is the current pick's (a chain's second pick starts afresh)
            g2 = go[:, None]
            self.centre, self.floor, self.half = w(g2, I.centre[pc], self.centre), w(go, I.floor[pc], self.floor), w(g2, S.rack[slot], self.half)
            self.drop_z, self.start_z, self.start_pos = w(go, I.drop_z[pc], self.drop_z), w(go, body[:, 2], self.start_z), w(g2, body, self.start_pos)
            self.rack_at, self.rack_on = w(g2, I.rack_at[pc], self.rack_at), self.rack_on & ~go
        pc = w(self.inst >= 0, self.inst, self.ninst)
        sl = I.slot[pc]  # the rack only once the object's bottom is over its floor (TwinEnv._bottom, the same height)
        zrow = self.xmat[self.ar, S.body[sl]][:, 2, :].double()  # the body's rotation, its world-z row
        bottom = self.xpos[self.ar, S.body[sl], 2].double() + (zrow * S.grasp[sl]).sum(1) - S.bottom[sl]
        at = self.rack_at[:, 2].double()
        above = bottom >= at - 0.002
        # held lower than planned: at the end of the lowering the floor and target go to its bottom (TwinEnv._appear)
        low = ~above & ~self.pick_on & (self._t >= I.kr[pc] - tt.LOWER_SETTLE) & (bottom >= at - tt.RACK_LOWER_MAX_M)
        rack = mask & (self.inst >= 0) & ~self.rack_on & (self._t >= I.kr[pc] - tt.RACK_LEAD) & (above | low)
        dz = w(rack & low, bottom - 0.002 - at, 0.0).float()
        self.rack_at[:, 2] += dz
        self.centre[:, 2] += dz
        self.floor += dz
        self.drop_z = torch.minimum(self.drop_z, w(rack & low, self.floor - tt.DROP_M, self.drop_z))
        for which in (self.m_counter, S.m_target[sl]):  # the counter and the drawn target with it
            self.mocap[self.ar, which, 2] += dz
        self._set_mocap(S.m_place[I.slot[pc]], rack, self.rack_at)
        self.rack_on |= rack
        # lifted clear of its pick support: the support goes (TwinEnv._appear)
        lift = mask & (self.inst >= 0) & self.pick_on & (self._t > I.kg[pc]) & (bottom >= I.pick_top[pc] + tt.PICK_CLEAR_M)
        self._set_mocap(S.m_pick[sl], lift, torch.tensor([-5.0, 0.0, -2.0], device=self.tdev).expand(self.n, 3))
        self.pick_on &= ~lift

    # ---- batched observation, reward and step -------------------------------------------------------------------
    def _kp(self):
        return self.xpos[:, self.kp_body] + self.torch.einsum("nkij,kj->nki", self.xmat[:, self.kp_body], self.kp_local)

    def _palm(self):
        return self.torch.einsum("nsij,sjk->nski", self.xmat[:, self.wrist], self.palm_local)

    def _observe(self):
        torch, R, I, n, t = self.torch, self.R, self.I, self.n, self._t
        q, qd, kp = self.qpos[:, self.qadr], self.qvel[:, self.dadr], self._kp()
        if self.randomize:  # --randomize: noisy joints, velocities and keypoints in what the policies see
            on = self.drawn.float()
            q, qd, kp = (x + on.view(-1, *[1] * (x.dim() - 1)) * tt.DR[key] * torch.randn(x.shape, generator=self.gen, device=self.tdev)
                         for x, key in ((q, "obs_q_rad"), (qd, "obs_qd_rad_s"), (kp, "obs_keypoint_m")))
        ahead = torch.minimum(t[:, None] + self.future, R.last[t][:, None])  # within the run
        base = torch.cat([q, 0.1 * qd, kp.reshape(n, -1), (R.kp[ahead] - kp[:, None]).reshape(n, -1),
                          (R.q[ahead] - q[:, None]).reshape(n, -1), R.seen[ahead].reshape(n, -1).float()], 1)
        has = self.inst >= 0
        pc = torch.where(has, self.inst, self.ninst)
        side, body, up = I.side[pc], self.S.body[I.slot[pc]], self.S.up[I.slot[pc]]
        phase = torch.where(t < I.kg[pc], 1, torch.where(t <= I.kr[pc], 2, 3))
        grasp = kp[self.ar[:, None], tt.NK * side.clamp(min=0)[:, None] + self.grasp_k].mean(1)
        xb = self.xpos[self.ar, body]
        task = torch.cat([torch.stack([side == 0, side == 1, phase == 1, phase == 2, phase == 3], 1).float(), xb - grasp,
                          xb - self.centre, torch.einsum("nij,nj->ni", self.xmat[self.ar, body], up), self.grip[:, None].float()], 1)
        task = torch.where(has[:, None], task, 0.0)
        nxt = torch.minimum(t + 1, R.last[t])
        return torch.cat([base, task, R.waxes[nxt].reshape(n, -1), self._palm().reshape(n, -1),
                          ((self.end - t) / 250.0)[:, None]], 1).float()

    def _contacts(self):
        """Per world: grip (the active hand's thumb and another of its parts on the active object), touch (any robot geom
        on it), self-collision. Over the whole contact pool, the entries past nacon masked (no read of the count)."""
        torch, n = self.torch, self.n
        k = self.nacon[0].clamp(max=self.npool)
        g = self.c_geom.long()
        g1, g2, wd = g[:, 0], g[:, 1], self.c_world.long()
        ok = (torch.arange(self.npool, device=self.tdev) < k) & (g1 >= 0) & (g2 >= 0) & (wd >= 0) & (wd < n)
        ng = len(self.robot_geom) - 1
        g1, g2, wd = torch.where(ok, g1, ng), torch.where(ok, g2, ng), torch.where(ok, wd, 0)

        def any_per_world(x):
            return torch.zeros(n, dtype=torch.int32, device=self.tdev).index_add_(0, wd, (x & ok).int()) > 0
        selfcol = any_per_world(self.robot_geom[g1] & self.robot_geom[g2])
        s1, s2 = self.slot_of_geom_t[g1], self.slot_of_geom_t[g2]
        slot = torch.where(s1 >= 0, s1, s2)
        other = torch.where(s1 >= 0, g2, g1)
        pc = torch.where(self.inst >= 0, self.inst, self.ninst)
        active = torch.where(self.inst >= 0, self.I.slot[pc], -2)[wd]
        side = self.I.side[pc][wd]
        rel = (slot >= 0) & (slot == active)
        touch = any_per_world(rel & self.robot_geom[other])
        mine = rel & (self.hand_side[other] == side)
        thumb, rest = any_per_world(mine & self.thumb[other]), any_per_world(mine & ~self.thumb[other])
        return thumb & rest, touch, selfcol

    def step(self, actions, active=None, auto=True, as_torch=False):
        torch = self.torch
        with self._on_stream():
            active = torch.ones(self.n, dtype=torch.bool, device=self.tdev) if active is None else torch.as_tensor(np.asarray(active) if not torch.is_tensor(active) else active, dtype=torch.bool, device=self.tdev)
            actions = torch.as_tensor(actions if torch.is_tensor(actions) else np.asarray(actions, np.float32), dtype=torch.float32, device=self.tdev)
            out = self._step(actions, active, auto)
        if as_torch:
            return out
        obs, r, done, info, t = out
        return obs.cpu().numpy(), r.double().cpu().numpy(), done.cpu().numpy(), info.double().cpu().numpy(), t.cpu().numpy()

    def step_begin(self, actions, active=None):
        """step()'s first half, asynchronous: the targets in and the physics launched. step_end() finishes the step (it
        holds the step's one host read). MultiGpuVecEnv launches every GPU's physics before finishing any."""
        torch = self.torch
        with self._on_stream():
            active = torch.ones(self.n, dtype=torch.bool, device=self.tdev) if active is None else torch.as_tensor(active, dtype=torch.bool, device=self.tdev)
            actions = torch.as_tensor(actions, dtype=torch.float32, device=self.tdev)
            self._begun = (actions, active, *self._step_pre(actions, active))

    def step_end(self, auto=True):
        """The rest of the step begun by step_begin(): torch tensors on this env's device, as step(as_torch=True)."""
        begun, self._begun = self._begun, None
        with self._on_stream():
            return self._step_post(*begun, auto)

    def _step(self, a_raw, active, auto):
        return self._step_post(a_raw, active, *self._step_pre(a_raw, active), auto)

    def _step_pre(self, a_raw, active):
        torch = self.torch
        nonfinite = ~torch.isfinite(a_raw).all(1)  # a NaN or inf target: that world ends as an unstable one (as TwinEnv)
        a = torch.nan_to_num(torch.clamp(a_raw, self.lo, self.hi))
        self.ctrl[:, self.act] = torch.where(active[:, None], a, self.ctrl[:, self.act])
        self._physics()
        return a, nonfinite

    def _step_post(self, a_raw, active, a, nonfinite, auto):
        torch, R, I, S, n, w = self.torch, self.R, self.I, self.S, self.n, self.torch.where
        NS, NK = tt.NS, tt.NK
        qpos, qvel = self.qpos, self.qvel
        bad = ~torch.isfinite(qpos).all(1) | ~torch.isfinite(qvel).all(1) | (torch.nan_to_num(qvel, nan=1e9).abs().amax(1) > 1e3)
        bad = bad | (nonfinite & active)
        self._t = w(active, torch.minimum(self._t + 1, R.last[self._t]), self._t)
        t = self._t
        q, kp = torch.nan_to_num(qpos[:, self.qadr]), torch.nan_to_num(self._kp())
        self.grip, touch, selfcol = self._contacts()
        # tracking (twin_train.reward, batched) with the flagged sides' weights
        fl = R.flagged[t]
        one = torch.ones((), device=self.tdev)
        wq, wk = torch.ones((n, tt.NJ), device=self.tdev), torch.ones((n, 2 * NK), device=self.tdev)
        for j in range(2):
            f = fl[:, j:j + 1]
            wq[:, NS * j:NS * j + 7] = w(f, tt.PALM_W_FLAGGED, one)
            wk[:, NK * j:NK * j + NK] = w(f, tt.PALM_W_FLAGGED, one)
            wk[:, NK * j + tt.PALM] = 1.0
        tw = R.track_w[t]  # (n, 2): a side whose reference is inside the body is tracked a little only (as TwinEnv.step)
        wq, wk = wq * tw.repeat_interleave(NS, 1), wk * tw.repeat_interleave(NK, 1)
        qr, kr_, rate = R.q[t], R.kp[t], R.q[t] - R.q[(t - 1).clamp(min=0)]
        track = tt.W_POSE * torch.exp(-(wq * (q - qr) ** 2).sum(1) / wq.sum(1) / tt.SIG_Q ** 2) \
            + tt.W_KP * torch.exp(-(wk * ((kp - kr_) ** 2).sum(2)).sum(1) / wk.sum(1) / tt.SIG_P ** 2)
        track = track * tw.amax(1)
        pen = tt.C_RATE * (((a - self.a_prev) - rate) ** 2).mean(1) + tt.C_LIMIT * (a_raw - a).abs().mean(1) + tt.C_SELF * selfcol
        r = track - pen
        pa = self._palm()
        err = torch.rad2deg(torch.arccos(torch.clamp((pa * R.waxes[t]).sum(-1), -1.0, 1.0)))  # tt.axis_errors: (n, 2, 2)
        has_ax = R.has_axes[t]
        live = R.scored[t] & has_ax
        gain = torch.exp(-(torch.nan_to_num(err) ** 2).sum(2) / (2 * tt.SIG_ANG ** 2))
        palm_t = w(live.any(1), tt.W_PALM * (gain * live).sum(1) / live.sum(1).clamp(min=1), 0.0)
        r = r + palm_t
        vr, vpx = tt.video_terms_torch(R, t, kp)  # the hands where the video saw them (twin_train's, beside the numpy one)
        r = r + vr
        err = w(has_ax[..., None], err, float("nan"))
        cols = []
        for j in range(2):
            c, kc = slice(NS * j, NS * j + NS), slice(NK * j, NK * j + NK)
            e = (q[:, c] - qr[:, c]).abs()
            dist = (kp[:, kc] - kr_[:, kc]).norm(dim=2)
            cols += [e[:, :7].mean(1), e[:, 7:].mean(1), dist[:, tt.PALM], dist[:, tt.TIPS].mean(1), R.scored[t, j].float()]
        info = torch.zeros((n, tt.NINFO), device=self.tdev)
        info[:, :10] = torch.stack(cols, 1)
        info[:, 10], info[:, 20], info[:, 21] = selfcol.float(), -1.0, -1.0
        info[:, 23:27], info[:, 27:29], info[:, 29:31] = err.reshape(n, 4), fl.float(), vpx
        # task terms for the worlds with an object in play
        has = self.inst >= 0
        pid = w(has, self.inst, self.ninst)
        slot = I.slot[pid]
        body, dadr, reach = S.body[slot], S.dadr[slot], S.reach[slot].float()
        side, kg, kr = I.side[pid], I.kg[pid], I.kr[pid]
        rot, xb = self.xmat[self.ar, body], self.xpos[self.ar, body]
        pos = xb + rot[:, :, 0] * reach[:, None]
        up = ((rot[:, 2, :] * S.up[slot]).sum(1).abs() >= tt.UPRIGHT_COS) | I.pan[pid]  # its up axis at rest
        moved = (xb[:, :2].double() - self.start_pos[:, :2]).norm(dim=1) >= tt.MOVED_M
        inside = moved & ((pos[:, :2] - self.centre[:, :2]).abs() <= self.half).all(1) \
            & (pos[:, 2] >= self.floor - 0.02) & (pos[:, 2] <= self.floor + 0.3)
        vel = qvel.gather(1, dadr[:, None] + torch.arange(3, device=self.tdev))
        resting = vel.norm(dim=1) < tt.REST_MPS
        phase = w(t < kg, 1, w(t <= kr, 2, 3))
        o = NK * side.clamp(min=0)  # tt.object_centre: the held object's point, at its hold in tt.hand_frame
        palm = kp[self.ar, o + tt.PALM]
        fwd = palm - kp[self.ar, o]
        nrm = torch.linalg.cross(kp[self.ar, o + 2] - kp[self.ar, o + 3], fwd) * w(side == 1, tt.PALM_SIDE[1], tt.PALM_SIDE[0])[:, None]
        fwd, nrm = fwd / fwd.norm(dim=1, keepdim=True).clamp(min=1e-9), nrm / nrm.norm(dim=1, keepdim=True).clamp(min=1e-9)
        hold = I.hold[pid].to(palm.dtype)
        aim = palm + hold[:, :1] * nrm + hold[:, 1:2] * fwd + hold[:, 2:] * torch.linalg.cross(nrm, fwd)
        g, tch = self.grip, touch
        reach_t = tt.W_REACH * torch.exp(-((aim - xb) ** 2).sum(1) / tt.SIG_REACH ** 2)
        hold_t, carry_t = tt.W_HOLD * g.float(), tt.W_CARRY * g * torch.exp(-((pos - self.centre) ** 2).sum(1) / tt.SIG_CARRY ** 2)
        place_t = tt.W_PLACE * (inside & ~tch & resting & up).float()
        task = w(phase == 1, reach_t, w(phase == 2, hold_t + carry_t, place_t))
        drop = has & ~self.dropped & (pos[:, 2] < self.drop_z) & ~inside
        self.dropped = self.dropped | drop
        r = r + w(has, task - tt.DROP_PENALTY * drop, 0.0)
        # telemetry: the reward's terms (as above, apart), the steps per phase with the applied targets' gap to the
        # reference, the failure-mode steps, how far each episode got; a world gone unstable now left out (not finite)
        m = active & ~bad
        ph = w(has, phase, 0)  # TEL_PHASES index
        comp = torch.stack([track, palm_t, vr, w(has & (phase == 1), reach_t, 0.0), w(has & (phase == 2), hold_t, 0.0),
                            w(has & (phase == 2), carry_t, 0.0), w(has & (phase == 3), place_t, 0.0),
                            w(has, -tt.DROP_PENALTY * drop.float(), 0.0), -pen], 1).double()
        self.tel_terms += w(m[:, None], torch.nan_to_num(comp), 0.0).sum(0)
        self.tel_steps += m.sum()
        gap = (a - qr).abs()  # per side (arm, fingers); the working hand's where an object is in play, else both
        gs = [torch.stack([gap[:, NS * j:NS * j + 7].mean(1), gap[:, NS * j + 7:NS * j + NS].mean(1)], 1) for j in range(2)]
        gs = w((has & (side == 1))[:, None], gs[1], w(has[:, None], gs[0], (gs[0] + gs[1]) / 2))
        self.tel_phase.index_add_(0, ph, m.long())
        self.tel_gap.index_add_(0, ph, w(m[:, None], gs, 0.0).double())
        arm_step = (a - self.a_prev)[:, self.arm_cols]
        snap = arm_step.abs().amax(1) > tt.PALM_TURN_JUMP_RAD
        own = (arm_step - rate[:, self.arm_cols]).abs().amax(1) > tt.PALM_TURN_JUMP_RAD  # beyond the reference's own step
        fast = torch.zeros_like(active)
        if self.palm_prev is not None:
            turn = torch.rad2deg(torch.arccos(torch.clamp((pa * self.palm_prev).sum(-1), -1.0, 1.0))).amax((1, 2))
            fast = (turn > FAST_PALM_DEG) & ~self.tel_fresh
        self.palm_prev = pa.clone()
        self.tel_fresh = self.tel_fresh & ~active
        self.tel_safety += torch.stack([(selfcol & m).sum(), (snap & m).sum(), (own & m).sum(), (fast & m).sum()])
        self.ep_grip = self.ep_grip | (active & has & (phase == 2) & g)
        tinfo = torch.stack([phase.float(), g.float(), inside.float(), (~tch).float(), resting.float(), up.float(), self.dropped.float(),
                             (xb[:, 2].double() - self.start_z).float()], 1)
        info[:, 11:19] = w(has[:, None], tinfo, info[:, 11:19])
        info[:, 20], info[:, 21] = w(has, pid, -1).float(), w(has, side, -1).float()
        info[:, 19] = r
        self.a_prev = w(active[:, None], a, self.a_prev)
        palm_off = w(R.scored[t], info[:, [2, 7]], 0.0).amax(1)
        failed = (((palm_off > tt.TERM_M) | self.dropped) if self.terminate else torch.zeros_like(bad)) | bad
        done = (t >= self.end) | failed
        info[:, 31] = ((t >= self.end) & ~failed).float()  # a time limit: PPO bootstraps it
        # telemetry: each ending episode by its pick and start kind (TEL_ENDS), before an auto reset rewrites the world
        dn = done & active
        placed_now = has & (phase == 3) & inside & ~tch & resting & ~bad
        lost = (palm_off > tt.TERM_M) & self.terminate & ~self.dropped & ~bad
        fail_at = [dn & self.dropped & (ph == k) for k in (1, 2, 3)] + [dn & lost & (ph == k) for k in (0, 1, 2, 3)]  # the phase at the end
        quarter = (4 * (t - kg) // (kr - kg).clamp(min=1)).clamp(0, 3)  # of the grasp-to-release time
        fail_at += [dn & self.dropped & (ph == 2) & (quarter == k) for k in range(4)]
        ends = torch.stack([dn, dn & (info[:, 31] > 0), dn & self.dropped, dn & lost, dn & bad,
                            dn & self.ep_grip, dn & placed_now, dn & placed_now & up,
                            dn & self.ep_grip & placed_now & up & ~self.dropped, *fail_at], 1).long()
        # by its pick: the one in play, else the planned first (its object not yet out); none (a tracking window): row 0
        self.tel_ep.index_put_((w(has, self.inst, self.plan[:, 0]) + 1, self.start_kind), ends, accumulate=True)
        # unstable: back onto the demo, the episode ends, counted
        demo = self.qpos0.expand(n, -1).clone()
        demo[:, self.qadr] = R.q[t]
        qpos.copy_(w(bad[:, None], demo, qpos))
        qvel.masked_fill_(bad[:, None], 0.0)
        self.fresh |= bad
        ab = (active & bad)[:, None]
        row = torch.zeros_like(info)
        row[:, 20], row[:, 22], row[:, 19], row[:, 29:31] = self.inst.float(), 1.0, -tt.DROP_PENALTY, -1.0
        row[:, 21] = -1.0
        info = w(ab, row, info)
        r = w(ab[:, 0], -tt.DROP_PENALTY, r)
        # as TwinEnv: objects appear, rack floors come, on every stable step where one is due (pending), and at the
        # start of the episodes that begin now (one _appear for both: they touch their own worlds only)
        reset = (done & active) if auto else torch.zeros_like(done)
        pending = active & ~bad & ~done & (((self.plan >= 0) & ~self.placed).any(1) | ((self.inst >= 0) & (~self.rack_on | self.pick_on)))
        cnt, nbad, npend = torch.stack([reset.sum(), bad.sum(), pending.sum()]).tolist()  # the one read per step
        if cnt:  # those worlds, in index order (a stable sort: no read of where they are)
            idx = torch.sort((~reset).to(torch.uint8), stable=True).indices[:cnt]
            self._reset_rows(idx, [None] * cnt)
        if cnt or npend:  # a demo start's state is whole, and xpos still the old episode's: its next step's pending
            self._appear(pending | (reset & ~self.demo_row), w(reset[:, None, None], R.kp[self._t], kp) if cnt else kp)
        if cnt or nbad or npend:  # npend alone: the kinematics may run on an unchanged state (the same positions)
            self._commit(bool(cnt or nbad))
        r = w(active, r, 0.0)
        return self._observe(), r, done & active, w(active[:, None], info, 0.0), self._t.clone()



class MultiGpuVecEnv:
    """Several GpuVecEnv seen as one (twin_train --gpus K): the worlds split evenly over K devices (cuda:0..K-1), part i
    seeded seed + 1000 i, one learner. Each step launches every part's physics first (step_begin, asynchronous) and then
    finishes the parts in turn (step_end: one host read each), so the GPUs simulate at the same time from one thread
    (Warp's default device is process-global: threads would race on it). Results are gathered to the first device,
    where the policy and the PPO update run. Interface as GpuVecEnv's: n, tdev, config, reset, step, close, t, overflow."""
    torch_step = True

    def __init__(self, sim, ref, n: int, seed: int, devices, randomize: bool = False):
        import torch

        k = len(devices)
        if n < k:
            raise ValueError(f"{n} worlds over {k} GPUs")
        sizes = [n // k + (i < n % k) for i in range(k)]
        self.parts = [GpuVecEnv(sim, ref, s_, seed + 1000 * i, device=d, randomize=randomize)
                      for i, (s_, d) in enumerate(zip(sizes, devices))]
        self.torch, self.n, self.devices, self.sizes, self.ref = torch, n, list(devices), sizes, ref
        self.tdev = self.parts[0].tdev
        self.cuts = np.cumsum([0, *sizes])

    def _rows(self, i, x):
        return None if x is None else x[self.cuts[i]:self.cuts[i + 1]]

    def _gather(self, outs):
        return tuple(self.torch.cat([o[j].to(self.tdev) for o in outs]) for j in range(len(outs[0])))

    def config(self, mix, terminate):
        for p in self.parts:
            p.config(mix, terminate)

    def reset(self, specs=None, as_torch=False):
        specs = specs or [None] * self.n
        obs, t = self._gather([p.reset(self._rows(i, specs), as_torch=True) for i, p in enumerate(self.parts)])
        return (obs, t) if as_torch else (obs.cpu().numpy(), t.cpu().numpy())

    def step(self, actions, active=None, auto=True, as_torch=False):
        torch = self.torch
        actions = torch.as_tensor(actions if torch.is_tensor(actions) else np.asarray(actions, np.float32), dtype=torch.float32, device=self.tdev)
        if active is not None:
            active = torch.as_tensor(np.asarray(active) if not torch.is_tensor(active) else active, dtype=torch.bool, device=self.tdev)
        # every part's rows onto its device first: copied on the first device's stream before any physics is queued
        # there (a copy issued after part 0's launch would wait for its physics and so hold the other parts back)
        acts = [self._rows(i, actions).to(p.tdev) for i, p in enumerate(self.parts)]
        lives = [None if active is None else self._rows(i, active).to(p.tdev) for i, p in enumerate(self.parts)]
        for p, a_, l_ in zip(self.parts, acts, lives):
            p.step_begin(a_, l_)
        obs, r, done, info, t = self._gather([p.step_end(auto) for p in self.parts])
        if as_torch:
            return obs, r, done, info, t
        return obs.cpu().numpy(), r.double().cpu().numpy(), done.cpu().numpy(), info.double().cpu().numpy(), t.cpu().numpy()

    def close(self):
        for p in self.parts:
            p.close()

    @property
    def t(self) -> np.ndarray:
        return np.concatenate([p.t for p in self.parts])

    @property
    def overflow(self) -> dict:
        out = {}
        for p in self.parts:
            for key, v in p.overflow.items():
                out[key] = out.get(key, 0) + v
        return out

def sim_gap(sim, ref, gpu, specs, scale: float) -> dict:
    """The same actions (the twin's own next joint answers) through the CPU reference env and the GPU env, episode by
    episode (spec: start, length, plan): how far the GPU sim's palm points, fingertips and objects end up from the CPU
    sim's (worker metres), and how often they agree on hand-object contact and self-collision."""
    rows = {"palm": [], "tips": [], "obj": [], "grip_agree": [], "selfcol_agree": [], "steps": 0}
    cpu = tt.TwinEnv(sim, ref, 0, terminate=False)
    gpu.config({"primitive": 0.0, "chain": 0.0}, False)
    for r0 in range(0, len(specs), gpu.n):
        batch = specs[r0:r0 + gpu.n]
        gpu.reset(batch + [(0, 1, [])] * (gpu.n - len(batch)))
        traces = []
        for spec in batch:  # CPU traces first, the GPU then steps all of them together
            cpu.reset(*spec)
            tr = []
            for _ in range(spec[1]):
                _, _, _, info = cpu.step(ref.q[min(cpu.t + 1, ref.last[cpu.t])])
                obj = cpu.d.xpos[cpu.inst["slot"]["body"]].copy() if cpu.inst is not None else None
                tr.append((tt.keypoints(sim, cpu.d).copy(), obj, info[12] > 0, info[10] > 0))
            traces.append(tr)
        for k in range(max(s[1] for s in batch)):
            act = np.array([ref.q[min(t + 1, ref.last[t])] for t in gpu.t])
            alive = np.array([i < len(batch) and k < batch[i][1] for i in range(gpu.n)])
            _, _, _, info, _ = gpu.step(act, alive, auto=False)
            kp, inst, xpos = gpu._kp().cpu().numpy(), gpu.inst.cpu().numpy(), gpu.xpos.cpu().numpy()
            for i in np.flatnonzero(alive):
                ckp, cobj, cgrip, cself = traces[i][k]
                rows["palm"].append(np.linalg.norm(kp[i, [tt.PALM, tt.NK + tt.PALM]] - ckp[[tt.PALM, tt.NK + tt.PALM]], axis=1).mean())
                rows["tips"].append(np.linalg.norm(kp[i, list(range(4, 9)) + list(range(13, 18))] - ckp[list(range(4, 9)) + list(range(13, 18))], axis=1).mean())
                if cobj is not None and inst[i] >= 0:
                    rows["obj"].append(np.linalg.norm(xpos[i, gpu.slot_body[gpu.inst_slot[inst[i]]]] - cobj))
                    rows["grip_agree"].append(bool(info[i, 12] > 0) == cgrip)
                rows["selfcol_agree"].append(bool(info[i, 10] > 0) == cself)
                rows["steps"] += 1
    stat = lambda v, k=scale: {"mean": round(float(np.mean(v)) * k, 4), "p50": round(float(np.median(v)) * k, 4),  # noqa: E731
                               "p90": round(float(np.percentile(v, 90)) * k, 4)} if len(v) else None
    return {"steps": rows["steps"], "palm_m": stat(rows["palm"]), "fingertips_m": stat(rows["tips"]), "object_m": stat(rows["obj"]),
            "grip_agreement": round(float(np.mean(rows["grip_agree"])), 3) if rows["grip_agree"] else None,
            "self_collision_agreement": round(float(np.mean(rows["selfcol_agree"])), 3) if rows["selfcol_agree"] else None,
            "how": "replay of the twin's joint answers, the same actions in both sims; distances between the two sims' "
                   "palm points, fingertips and objects (worker metres)"}


def mjw_version() -> str:
    from importlib.metadata import version

    return version("mujoco-warp")
