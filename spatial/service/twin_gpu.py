"""GPU-batched simulation for twin_train.py (--sim gpu): MuJoCo Warp steps hundreds of copies of the twin's sim at once.

The model is twin_train.build_sim's own (the same MJCF, gains, contacts and objects; MuJoCo Warp collides its convex
meshes, boxes, cylinders and the plane itself, so no simplified collision model). Each control step runs SUBSTEPS
physics steps and the kinematics on the GPU as one captured CUDA graph, then copies the small per-world arrays back
(joints, body poses, contacts: a few MB) and computes observations, rewards and the task logic for every world at once
in numpy, mirroring twin_train.TwinEnv line for line (that class stays the reference and the CPU fallback). Episode
starts and object placement are per world events, done in Python only for the worlds that need them.

Inactive worlds (evaluation padding) keep stepping with their last targets; no caller reuses one without a reset.
Bitwise determinism is not claimed on CUDA (contacts are appended with atomics); on Warp's CPU device runs repeat.
Differences from the CPU env, all small and listed in metrics.json: MuJoCo Warp's solver and collision code are its own
(measured against the CPU sim by twin_train.sim_gap); an object waits until no hand keypoint is within its size of
its grasp point (the CPU env asks MuJoCo for penetrating contacts); a world that goes unstable (non-finite or runaway
state) is reset to the demo and its episode ends, as on the CPU. Needs warp-lang and mujoco-warp (the sim GPU venv,
AUGUR_PYTHON_SIM_GPU). The interface is twin_train.VecEnv's: n, config, reset, step, close.

randomize (twin_train --randomize): the episodes a world draws itself get twin_train.dr_sample's draw, as TwinEnv's do:
the model fields twin_train.DR_FIELDS are held per world (MuJoCo Warp's batched model fields, put_model batch_sizes;
written in place, so a captured CUDA graph stays valid), the object's start offset is applied where it appears, and
the observations of a drawn episode are noisy. A world reset to a given spec is nominal.
"""
from __future__ import annotations

import math

import numpy as np

import twin_train as tt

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
    def __init__(self, sim, ref, n: int, seed: int, device: str = "cuda:0", randomize: bool = False):
        import mujoco
        import mujoco_warp as mjw
        import warp as wp

        wp.config.quiet = True
        self.wp, self.mjw, self.mj, self.sim, self.ref, self.n, self.device = wp, mjw, mujoco, sim, ref, n, device
        m = sim.m
        self.randomize = randomize
        with wp.ScopedDevice(device):
            self.m = mjw.put_model(m, batch_sizes={k: n for k in tt.DR_FIELDS} if randomize else None)
            self.nconmax = NCON_PER_WORLD + NCON_PER_SLOT * len(sim.slots)
            self.njmax = NJ_PER_WORLD + NJ_PER_SLOT * len(sim.slots)
            self.d = mjw.make_data(m, nworld=n, nconmax=self.nconmax, njmax=self.njmax)
        self.graph = None
        self.rng = np.random.default_rng(seed)
        self.mix, self.terminate = {"primitive": 0.7, "chain": 0.0}, True
        helper = tt.TwinEnv(sim, ref, seed)  # the CPU env's episode lists: training windows clear of held-out steps
        self.track_starts, self.primitives, self.chains, self.synth = helper.track_starts, helper.primitives, helper.chains, helper.synth
        # --randomize: the nominal model fields, each world's (host copies, written to the device when changed), and per
        # world the object start offsets (x, y, yaw per plan place) and whether its episode is a drawn one
        self.nominal = {k: getattr(m, k).copy() for k in tt.DR_FIELDS} if randomize else None
        self.params = {k: np.repeat(v[None].astype(np.float32), n, axis=0) for k, v in self.nominal.items()} if randomize else None
        self.obj_off, self.drawn, self.params_dirty = np.zeros((n, 2, 3)), np.zeros(n, bool), np.zeros(n, bool)  # dirty: rows to upload
        # geom tables for contacts
        self.slot_of_geom = np.full(m.ngeom, -1)
        for i, s in enumerate(sim.slots):
            self.slot_of_geom[s["geoms"]] = i
        self.slot_body = np.array([s["body"] for s in sim.slots], int) if sim.slots else np.zeros(0, int)
        self.slot_dadr = np.array([s["dadr"] for s in sim.slots], int) if sim.slots else np.zeros(0, int)
        self.slot_reach = np.array([s["reach_off"] for s in sim.slots], float) if sim.slots else np.zeros(0)
        self.slot_size = np.array([(s.get("size_m") or [0.1])[0] / 2 for s in sim.slots], float) if sim.slots else np.zeros(0)
        self.inst_slot = np.array([i["slot"] for i in ref.instances] + [-2], int)  # [-1]: no instance in play
        # host copies of the state
        self.qpos0 = np.array(m.qpos0, float)
        self.qpos = np.tile(self.qpos0, (n, 1))
        self.qvel = np.zeros((n, m.nv))
        self.ctrl = np.zeros((n, m.nu))
        self.mocap = np.tile(np.array([-5.0, 0.0, -2.0]), (n, m.nmocap, 1))
        self.dirty = True
        # per world episode state
        z = lambda dtype=int, fill=0: np.full(n, fill, dtype)  # noqa: E731
        self.t, self.end, self.inst = z(), z(), z(int, -1)
        self.a_prev = np.zeros((n, tt.NJ))
        self.dropped, self.rack_on = z(bool, False), z(bool, False)
        self.plan = np.full((n, 2), -1)
        self.placed = np.zeros((n, 2), bool)
        self.centre, self.start_pos = np.zeros((n, 3)), np.zeros((n, 3))
        self.floor, self.drop_z, self.start_z = np.zeros(n), np.zeros(n), np.zeros(n)
        self.half, self.rack_at = np.zeros((n, 2)), np.zeros((n, 3))
        self.grip = np.zeros(n, bool)
        self.fresh = np.zeros(n, bool)  # worlds reset since the last upload: mjw.reset_data clears their solver state
        self.overflow = {"contacts_dropped_steps": 0, "constraints_full_steps": 0}
        self._read()

    # ---- device <-> host -------------------------------------------------------------------------------------
    def _write(self):
        wp = self.wp
        if self.params_dirty.any():  # --randomize: the reset worlds' model fields, scattered into their rows in place (one
            # small upload and one kernel per field, whatever the rows; a captured graph keeps its pointers)
            rows = np.flatnonzero(self.params_dirty)
            idx = wp.array(rows.astype(np.int32), dtype=wp.int32, device=self.device)
            for k, v in self.params.items():
                arr = getattr(self.m, k)
                width = v[0].size  # floats per world
                flat = wp.array(ptr=arr.ptr, dtype=wp.float32, shape=(self.n, width), device=self.device)  # the same memory
                src = wp.array(v[rows].reshape(len(rows), width), dtype=wp.float32, device=self.device)
                wp.launch(_scatter_rows(), dim=(len(rows), width), inputs=[src, idx], outputs=[flat], device=self.device)
            self.params_dirty[:] = False
        if self.fresh.any():  # as the CPU env's mj_resetData: no warm start or other state carried over
            self.mjw.reset_data(self.m, self.d, reset=wp.array(self.fresh, dtype=bool, device=self.device))
            self.fresh[:] = False
        self.d.qpos.assign(wp.array(self.qpos.astype(np.float32), dtype=wp.float32, device=self.device))
        self.d.qvel.assign(wp.array(self.qvel.astype(np.float32), dtype=wp.float32, device=self.device))
        self.d.mocap_pos.assign(wp.array(self.mocap.astype(np.float32), dtype=wp.vec3, device=self.device))
        self.dirty = False

    def _read(self, contacts=False):
        d = self.d
        self.qpos, self.qvel = d.qpos.numpy().astype(float), d.qvel.numpy().astype(float)
        self.xpos, self.xmat = d.xpos.numpy().astype(float), d.xmat.numpy().astype(float).reshape(self.n, -1, 3, 3)
        if contacts:
            k = int(d.nacon.numpy()[0])
            if k > d.contact.geom.shape[0]:  # MuJoCo Warp drops contacts past its pool: counted for provenance
                self.overflow["contacts_dropped_steps"] += 1
            if int(d.nefc.numpy().max()) >= self.njmax:
                self.overflow["constraints_full_steps"] += 1
            k = min(k, d.contact.geom.shape[0])
            self.cg = d.contact.geom.numpy()[:k]
            self.cw = d.contact.worldid.numpy()[:k]
            self.cd = d.contact.dist.numpy()[:k]

    def _kinematics(self):
        with self.wp.ScopedDevice(self.device):
            if self.dirty:
                self._write()
            self.mjw.kinematics(self.m, self.d)
        self._read()

    def _physics(self):
        wp, mjw = self.wp, self.mjw
        with wp.ScopedDevice(self.device):
            if self.dirty:
                self._write()
            self.d.ctrl.assign(wp.array(self.ctrl.astype(np.float32), dtype=wp.float32, device=self.device))

            def run():
                for _ in range(tt.SUBSTEPS):
                    mjw.step(self.m, self.d)
                mjw.kinematics(self.m, self.d)  # positions of the new state, as the CPU env's mj_kinematics
            if wp.get_device(self.device).is_cuda:
                if self.graph is None:
                    with wp.ScopedCapture() as cap:
                        run()
                    self.graph = cap.graph
                wp.capture_launch(self.graph)
            else:
                run()
        self._read(contacts=True)

    # ---- the VecEnv interface ----------------------------------------------------------------------------------
    def config(self, mix, terminate):
        self.mix, self.terminate = mix, terminate

    def reset(self, specs=None):
        specs = specs or [None] * self.n
        for i, spec in enumerate(specs):
            self._reset_world(i, spec)
        self._kinematics()
        return self._observe(), self.t.copy()

    def close(self):
        self.graph = None

    def _reset_world(self, i, spec):
        sim, ref = self.sim, self.ref
        start, length, plan = spec if spec else tt.sample_episode(self, self.rng)
        if self.randomize:  # a drawn episode gets a --randomize draw, a given spec the nominal model
            dr = None if spec else tt.dr_sample(sim, self.rng, self.nominal, bvh=False)  # bvh: the CPU sim's only
            for k, v in (dr["model"] if dr else self.nominal).items():
                self.params[k][i] = v
            self.obj_off[i], self.drawn[i], self.params_dirty[i] = dr["object"] if dr else 0.0, dr is not None, True
        self.qpos[i] = self.qpos0
        self.qpos[i, sim.qadr] = ref.q[start]
        for s in sim.slots:
            self.qpos[i, s["qadr"]:s["qadr"] + 7] = [*s["park"], 1, 0, 0, 0]
        self.qvel[i] = 0
        self.ctrl[i, sim.act] = ref.q[start]
        self.mocap[i] = [-5.0, 0.0, -2.0]
        if ref.layout.get("sink") is not None:
            self.mocap[i, sim.sink] = [*ref.layout["sink"][:2], ref.layout["work_z"]]
        self.t[i], self.end[i] = int(start), int(min(start + length, ref.last[start]))  # never past its run's end
        self.a_prev[i] = ref.q[start]
        self.plan[i] = -1
        self.plan[i, :len(plan)] = plan[:2]
        self.placed[i], self.inst[i], self.dropped[i], self.rack_on[i], self.grip[i] = False, -1, False, False, False
        self.fresh[i] = True
        self._appear(i, ref.kp[start])
        self.dirty = True

    def _appear(self, i, kp):
        """twin_train.TwinEnv._appear for world i; the hand-in-the-way test is kinematic (keypoints near the object)."""
        sim, ref = self.sim, self.ref
        for n_, pid in enumerate(self.plan[i]):
            if pid < 0 or self.placed[i, n_] or ref.instances[pid]["appear"] > self.t[i]:
                continue
            inst = ref.instances[pid]
            s = sim.slots[inst["slot"]]
            pick, yaw = inst["pick"], math.atan2(inst["u_pick"][1], inst["u_pick"][0]) if s["reach_off"] else 0.0
            if self.drawn[i]:  # --randomize: this episode's start offset (x, y, yaw)
                off = self.obj_off[i, n_]
                pick, yaw = pick + [off[0], off[1], 0.0], yaw + off[2]
            rot = tt._yaw(yaw)
            body = pick - rot @ s["grasp_local"]
            if self.t[i] < inst["kg"] - 2 and np.min(np.linalg.norm(kp - pick, axis=1)) < self.slot_size[inst["slot"]] + 0.01:
                continue  # a hand is where the object goes: try again next step
            foot = pick + rot @ [s["reach_off"], 0, 0]
            self.qpos[i, s["qadr"]:s["qadr"] + 7] = [*body, math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
            self.qvel[i, s["dadr"]:s["dadr"] + 6] = 0
            self.mocap[i, s["mocap"]["pick"]] = [foot[0], foot[1], pick[2] - s["bottom"]]
            rot_p = tt._yaw(math.atan2(inst["u_place"][1], inst["u_place"][0]))
            centre = inst["place"] + rot_p @ [s["reach_off"], 0, 0]
            floor = inst["place"][2] - s["bottom"] - 0.005
            self.mocap[i, s["mocap"]["target"]] = [centre[0], centre[1], floor]
            self.inst[i], self.placed[i, n_], self.grip[i] = pid, True, False
            self.centre[i], self.floor[i], self.half[i] = [centre[0], centre[1], floor + 0.1], floor, s["rack"]
            self.drop_z[i] = min(inst["pick"][2] - s["bottom"], floor) - tt.DROP_M
            self.start_z[i], self.start_pos[i] = body[2], body
            self.rack_at[i], self.rack_on[i] = [centre[0], centre[1], floor], False
            self.dirty = True
        pid = self.inst[i]
        if pid >= 0 and not self.rack_on[i] and self.t[i] >= ref.instances[pid]["kr"] - tt.RACK_LEAD:
            self.mocap[i, sim.slots[ref.instances[pid]["slot"]]["mocap"]["place"]] = self.rack_at[i]
            self.rack_on[i] = True
            self.dirty = True

    # ---- batched observation, reward and step -------------------------------------------------------------------
    def _kp(self):
        sim = self.sim
        return self.xpos[:, sim.kp_body] + np.einsum("nkij,kj->nki", self.xmat[:, sim.kp_body], sim.kp_local)

    def _palm(self):
        return np.einsum("nsij,sjk->nski", self.xmat[:, self.sim.wrist], self.sim.palm_local)

    def _observe(self):
        sim, ref, n = self.sim, self.ref, self.n
        q, qd, kp = self.qpos[:, sim.qadr], self.qvel[:, sim.dadr], self._kp()
        w = np.flatnonzero(self.drawn)
        if len(w):  # --randomize: noisy joints, velocities and keypoints in what the policies see (copies: fancy indexing)
            for x, key in ((q, "obs_q_rad"), (qd, "obs_qd_rad_s"), (kp, "obs_keypoint_m")):
                x[w] += self.rng.normal(0.0, tt.DR[key], x[w].shape)
        ahead = np.minimum(self.t[:, None] + np.array(tt.FUTURE)[None], ref.last[self.t][:, None])  # within the run
        base = np.concatenate([q, 0.1 * qd, kp.reshape(n, -1), (ref.kp[ahead] - kp[:, None]).reshape(n, -1),
                               (ref.q[ahead] - q[:, None]).reshape(n, -1), ref.seen[ahead].reshape(n, -1).astype(float)], axis=1)
        task = np.zeros((n, 15))
        w = np.flatnonzero(self.inst >= 0)
        if len(w):
            inst = self.inst[w]
            side = np.array([ref.instances[p]["side"] for p in inst])
            kg = np.array([ref.instances[p]["kg"] for p in inst])
            kr = np.array([ref.instances[p]["kr"] for p in inst])
            body = self.slot_body[self.inst_slot[inst]]
            phase = np.where(self.t[w] < kg, 1, np.where(self.t[w] <= kr, 2, 3))
            task[w, side] = 1
            task[w, 1 + phase] = 1
            grasp = kp[w[:, None], tt.NK * side[:, None] + np.array(tt.GRASP)[None]].mean(axis=1)
            task[w, 5:8] = self.xpos[w, body] - grasp
            task[w, 8:11] = self.xpos[w, body] - self.centre[w]
            task[w, 11:14] = self.xmat[w, body][:, :, 2]
            task[w, 14] = self.grip[w]
        nxt = np.minimum(self.t + 1, ref.last[self.t])
        return np.concatenate([base, task, ref.waxes[nxt].reshape(n, -1), self._palm().reshape(n, -1),
                               ((self.end - self.t) / 250.0)[:, None]], axis=1).astype(np.float32)

    def _contacts(self):
        """Per world: grip (the active hand's thumb and another of its parts on the active object), touch (any robot geom
        on it), self-collision."""
        sim, n = self.sim, self.n
        g1, g2, w = self.cg[:, 0], self.cg[:, 1], self.cw
        ok = (g1 >= 0) & (g2 >= 0) & (w >= 0) & (w < n)
        g1, g2, w = g1[ok], g2[ok], w[ok]
        selfcol = np.zeros(n, bool)
        np.logical_or.at(selfcol, w, sim.robot_geom[g1] & sim.robot_geom[g2])
        s1, s2 = self.slot_of_geom[g1], self.slot_of_geom[g2]
        slot = np.where(s1 >= 0, s1, s2)
        other = np.where(s1 >= 0, g2, g1)
        active = self.inst_slot[self.inst]
        side = np.array([self.ref.instances[p]["side"] if p >= 0 else -9 for p in self.inst])
        rel = (slot >= 0) & (slot == active[w])
        touch, thumb, rest = np.zeros(n, bool), np.zeros(n, bool), np.zeros(n, bool)
        np.logical_or.at(touch, w, rel & sim.robot_geom[other])
        mine = rel & (sim.hand_side[other] == side[w])
        np.logical_or.at(thumb, w, mine & sim.thumb[other])
        np.logical_or.at(rest, w, mine & ~sim.thumb[other])
        return thumb & rest, touch, selfcol

    def step(self, actions, active=None, auto=True):
        sim, ref, n = self.sim, self.ref, self.n
        active = np.ones(n, bool) if active is None else np.asarray(active, bool)
        a_raw = np.asarray(actions, float)
        a = np.clip(a_raw, sim.lo, sim.hi)
        self.ctrl[np.ix_(active, sim.act)] = a[active]
        self._physics()
        bad = ~np.isfinite(self.qpos).all(axis=1) | ~np.isfinite(self.qvel).all(axis=1) | (np.abs(np.nan_to_num(self.qvel, nan=1e9)).max(axis=1) > 1e3)
        self.t = np.where(active, np.minimum(self.t + 1, ref.last[self.t]), self.t)
        t = self.t
        q, kp = np.nan_to_num(self.qpos[:, sim.qadr]), np.nan_to_num(self._kp())
        self.grip, touch, selfcol = self._contacts()
        # tracking (twin_train.reward, batched) with the flagged sides' weights
        wq, wk = np.ones((n, tt.NJ)), np.ones((n, 2 * tt.NK))
        for j in range(2):
            f = ref.flagged[t, j]
            wq[f, tt.NS * j:tt.NS * j + 7] = tt.PALM_W_FLAGGED
            wk[f, tt.NK * j:tt.NK * j + tt.NK] = tt.PALM_W_FLAGGED
            wk[f, tt.NK * j + tt.PALM] = 1.0
        tw = ref.track_w[t]  # (n, 2): a side whose reference is inside the body is tracked a little only (as TwinEnv.step)
        wq, wk = wq * np.repeat(tw, tt.NS, axis=1), wk * np.repeat(tw, tt.NK, axis=1)
        qr, kr_, rate = ref.q[t], ref.kp[t], ref.q[t] - ref.q[np.maximum(t - 1, 0)]
        track = tt.W_POSE * np.exp(-(wq * (q - qr) ** 2).sum(1) / wq.sum(1) / tt.SIG_Q ** 2) \
            + tt.W_KP * np.exp(-(wk * ((kp - kr_) ** 2).sum(2)).sum(1) / wk.sum(1) / tt.SIG_P ** 2)
        track = track * tw.max(1)
        pen = tt.C_RATE * (((a - self.a_prev) - rate) ** 2).mean(1) + tt.C_LIMIT * np.abs(a_raw - a).mean(1) + tt.C_SELF * selfcol
        r = track - pen
        err = tt.axis_errors(self._palm(), ref.waxes[t])  # (n, 2, 2)
        live = ref.scored[t] & ref.has_axes[t]
        gain = np.exp(-(np.nan_to_num(err) ** 2).sum(2) / (2 * tt.SIG_ANG ** 2))
        r += np.where(live.any(1), tt.W_PALM * (gain * live).sum(1) / np.maximum(live.sum(1), 1), 0.0)
        vr, vpx = tt.video_terms(ref, t, kp)  # the hands where the video saw them (the CPU env's own function)
        r += vr
        err[~ref.has_axes[t]] = np.nan
        info = np.zeros((n, tt.NINFO))
        info[:, 29:31] = vpx
        for j in range(2):
            c, kc = slice(tt.NS * j, tt.NS * j + tt.NS), slice(tt.NK * j, tt.NK * j + tt.NK)
            e = np.abs(q[:, c] - qr[:, c])
            dist = np.linalg.norm(kp[:, kc] - kr_[:, kc], axis=2)
            info[:, 5 * j:5 * j + 5] = np.stack([e[:, :7].mean(1), e[:, 7:].mean(1), dist[:, tt.PALM], dist[:, tt.TIPS].mean(1),
                                                 ref.scored[t, j]], axis=1)
        info[:, 10], info[:, 20], info[:, 21] = selfcol, -1, -1
        info[:, 23:27], info[:, 27:29] = err.reshape(n, 4), ref.flagged[t]
        # task terms for the worlds with an object in play
        w = np.flatnonzero(self.inst >= 0)
        if len(w):
            pid = self.inst[w]
            insts = [ref.instances[p] for p in pid]
            slot = self.inst_slot[pid]
            body, dadr, reach = self.slot_body[slot], self.slot_dadr[slot], self.slot_reach[slot]
            side = np.array([x["side"] for x in insts])
            kg, kr = np.array([x["kg"] for x in insts]), np.array([x["kr"] for x in insts])
            pan = np.array([x["kind"] == "pan" for x in insts])
            rot = self.xmat[w, body]
            pos = self.xpos[w, body] + rot[:, :, 0] * reach[:, None]
            up = (np.abs(rot[:, 2, 2]) >= tt.UPRIGHT_COS) | pan
            moved = np.linalg.norm(self.xpos[w, body][:, :2] - self.start_pos[w, :2], axis=1) >= tt.MOVED_M
            inside = moved & np.all(np.abs(pos[:, :2] - self.centre[w, :2]) <= self.half[w], axis=1) \
                & (pos[:, 2] >= self.floor[w] - 0.02) & (pos[:, 2] <= self.floor[w] + 0.3)
            vel = self.qvel[w[:, None], dadr[:, None] + np.arange(3)[None]]
            resting = np.linalg.norm(vel, axis=1) < tt.REST_MPS
            phase = np.where(t[w] < kg, 1, np.where(t[w] <= kr, 2, 3))
            grasp = kp[w[:, None], tt.NK * side[:, None] + np.array(tt.GRASP)[None]].mean(axis=1)
            g, tch = self.grip[w], touch[w]
            task = np.where(phase == 1, tt.W_REACH * np.exp(-((grasp - self.xpos[w, body]) ** 2).sum(1) / tt.SIG_REACH ** 2),
                            np.where(phase == 2, tt.W_HOLD * g + tt.W_CARRY * g * np.exp(-((pos - self.centre[w]) ** 2).sum(1) / tt.SIG_CARRY ** 2),
                                     tt.W_PLACE * (inside & ~tch & resting & up)))
            drop = ~self.dropped[w] & (pos[:, 2] < self.drop_z[w]) & ~inside
            self.dropped[w] |= drop
            r[w] += task - tt.DROP_PENALTY * drop
            info[w, 11:19] = np.stack([phase, g, inside, ~tch, resting, up, self.dropped[w], self.xpos[w, body][:, 2] - self.start_z[w]], axis=1)
            info[w, 20], info[w, 21] = pid, side
        info[:, 19] = r
        self.a_prev = np.where(active[:, None], a, self.a_prev)
        palm_off = np.max(np.where(ref.scored[t], info[:, [2, 7]], 0.0), axis=1)
        done = (t >= self.end) | (self.terminate & ((palm_off > tt.TERM_M) | self.dropped)) | bad
        for i in np.flatnonzero(bad):  # unstable: back onto the demo, the episode ends, counted
            self.qpos[i] = self.qpos0
            self.qpos[i, sim.qadr] = ref.q[t[i]]
            self.qvel[i] = 0
            self.fresh[i], self.dirty = True, True
            if active[i]:
                info[i] = 0
                info[i, 20:23] = [self.inst[i], -1, 1]
                info[i, 19] = r[i] = -tt.DROP_PENALTY
                info[i, 29:31] = -1.0
        for i in np.flatnonzero(active & ~bad & ~done):  # as TwinEnv: objects appear, rack floors come, on every stable step
            if ((self.plan[i] >= 0) & ~self.placed[i]).any() or (self.inst[i] >= 0 and not self.rack_on[i]):
                self._appear(i, kp[i])
        if auto:
            for i in np.flatnonzero(done & active):
                self._reset_world(i, None)
        if self.dirty:
            self._kinematics()
        r = np.where(active, r, 0.0)
        return self._observe(), r, done & active, np.where(active[:, None], info, 0.0), self.t.copy()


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
            kp = gpu._kp()
            for i in np.flatnonzero(alive):
                ckp, cobj, cgrip, cself = traces[i][k]
                rows["palm"].append(np.linalg.norm(kp[i, [tt.PALM, tt.NK + tt.PALM]] - ckp[[tt.PALM, tt.NK + tt.PALM]], axis=1).mean())
                rows["tips"].append(np.linalg.norm(kp[i, list(range(4, 9)) + list(range(13, 18))] - ckp[list(range(4, 9)) + list(range(13, 18))], axis=1).mean())
                if cobj is not None and gpu.inst[i] >= 0:
                    rows["obj"].append(np.linalg.norm(gpu.xpos[i, gpu.slot_body[gpu.inst_slot[gpu.inst[i]]]] - cobj))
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
