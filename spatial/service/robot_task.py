"""Prompted robot tasks in a scanned world: a plan of steps (go, face, pick, place, release, wait) run on
robot_sim's scene, walking policies and grippers. One run is one episode for robot_dataset.py.

A person (or Claude, from their prompt) writes the plan; this runs it and records what happened, step by
step. Nothing here is learned: walking is the robot's own walking policy steered by A* and a heading
controller (robot_sim), reaching is damped least-squares IK on the arm, grasping is the gripper closing.

Plan (JSON):
  {"robot": "t2", "job": "<spatial job folder or null for a flat floor>", "spawn": [x, y, z] | place | null,
   "yaw": 0.0, "seconds": 60,
   "objects": [{"name": "table", "fixed": true, "kind": "table", "at": [x, y, z] | place, "size": [w, d, h], "yaw": 0.0,
                "asset": "<object job id or .glb>"},
               {"name": "box", "on": "table" | null, "at": [x, y, z] | place, "size": [0.04, 0.04, 0.06], "mass": 0.2,
                "color": [0.8, 0.1, 0.1]}],
   "steps": [{"go": [x, y, z] | place}, {"face": [x, y, z] | place}, {"pick": "box", "hand": "right"},
             {"go": ...}, {"place": [x, y, z] | place | "table", "hand": "right"}, {"release": "right"}, {"wait": 1.0}],
   "goal": {"box": "table"}}
Places (names) come from places.py (<job>/places.json, plus route_start / route_end); an object's name is
also a place. Positions are Augur world: metres, +Y up (robot_sim's frame notes); yaw turns about up.
A prop's "asset" is a generated object (assets.py): drawn by robot_camera at the prop's size, collided with as
boxes. "goal" names the prop (or "floor") each object should end on; the episode succeeds only if they do.

What each robot can do: every gripper robot walks, turns, carries a handed-over or picked object and
releases it. Only T2 reaches: G1, H1 and H1-2 run walking models with a rigid upper body, so "pick" and
"place" fail on them with that reason rather than faking it.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import numpy as np

import robot_sim as rs

FPS = 50
UP_MJ = np.array([0.0, 0.0, 1.0])
# Each reaching arm (robot_sim.ARMS, measured there by IK sweeps): its joints, and reach_at, where its hand's
# object should sit in the robot's root frame (MuJoCo: x forward, y left) for a top-down grasp at 0.8-1.0 m.
# T2's right hand reaches 0.20-0.40 m ahead and 0.15-0.30 m to the right; the middle leaves room for the walk.
REACH_SLACK_M = 0.06  # a stance further than this from reach_at: place moves its target to a reachable spot on the prop
# Stood further than this from reach_at: walk in again (once). Closer is _align's: a walk to a point a few cm away
# turned the body most of the way round and swung a hand into the table (the 12 cm gripper's test, 2026-11-12).
REWALK_M = 0.25
ALIGN_TOL_M, ALIGN_S = 0.03, 5.0  # then side-step and creep to within this of reach_at, for at most this long
HAND_SPEED = 0.25  # m/s of the IK target while reaching
JOINT_RATE = 2.0  # rad/s: arm targets move at most this fast toward the IK solution
# While IK drives an arm, the walking policy keeps balancing the robot but is shown that arm at its standing
# pose (spoofed joint observations): seeing its arms far from where it was trained to swing them, T2's policy
# drifted 35 cm and turned 30 deg during one reach. Holding a fixed standing pose instead (policy paused) is no
# balance at all: with the policy's gains T2 leaned 21 cm over planted feet, with 3x gains it fell over.
REACH_TOL_M = 0.025  # IK residual above this: out of reach
STOP_M = 0.08  # a "go" that ends a manipulation approach stops this close
STUCK_S = 4.0  # a walk that gets no closer for this long has run into something
# Looking at the hands: while it picks or places, a robot with neck joints turns its head toward the object.
# robot_camera's head camera sits 25 deg below the head's +X; at T2's grasp stance the box is ~64 deg down and
# ~42 deg right of the walking heading, at the corner of the 90 deg view or out of it.
HEAD = {"yaw": "aa_head_yaw_joint", "pitch": "head_pitch_joint", "link": "head_pitch_link", "camera_pitch_deg": 25.0}
HEAD_RATE = 1.0  # rad/s
BACK_OFF = (-0.25, 2.0)  # after a pick or place: walk back at this speed (m/s) for this long (s), clear of the table
OBJECT_COLOR = [0.9, 0.5, 0.1, 1]
MJ_TO_AUGUR = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])  # robot_sim.to_augur's turn: (x, y, z)_mj -> (x, z, -y)
GRIP_TIP_M = 0.025  # robot_sim.GRIP_POINT_Z: Augur's grasp point sits this far in from the finger tips
SLIP_M = 0.02  # a pick fails when the object ends this much further from the grasp point after the lift than when the gripper closed
# The makers' grippers (robot_sim.NATIVE_TIP_M, measured on the models): the most the tips reach past the grasp point
# over a close (Galbot S1 0.030, One Golf 0.046: their fingertips swing forward as they close).
PAYLOAD_KG = 1.0  # a robot robot_sim.PAYLOAD_KG has not measured (its carry checks: what each held at 0.5 m/s for 12 s)
PROP_COLOR = [0.55, 0.45, 0.35, 1]


class StepFailed(Exception):
    pass


class PlanError(ValueError):
    """A plan the world cannot serve: an unknown place, a malformed step."""


def load_plan(path_or_dict) -> dict:
    return path_or_dict if isinstance(path_or_dict, dict) else json.loads(Path(path_or_dict).read_text())


def resolve(job: Path | None, where, objects: dict | None = None) -> np.ndarray:
    """An Augur point from [x, y, z], an object's name, or a place name (places.py / the recorded route)."""
    if isinstance(where, (list, tuple, np.ndarray)):
        return np.asarray(where, float)
    if objects and where in objects:
        return np.asarray(objects[where]["center_augur"], float)
    if job is None:
        raise PlanError(f"unknown place {where!r} (no world to look it up in)")
    import places

    try:
        return np.asarray(places.resolve(job, where), float)
    except (KeyError, ValueError) as error:
        raise PlanError(f"unknown place {where!r}: {error}") from None


class Task:
    """One episode: the scene (robot_sim), its objects, the robot, and the step controllers."""

    def __init__(self, plan: dict, out: Path):
        import mujoco

        self.mj = mujoco
        self.plan, self.out = plan, out
        self.key = plan["robot"]
        if self.key not in rs.ROBOTS:
            raise ValueError(f"unknown robot {self.key!r}; one of {sorted(rs.ROBOTS)}")
        self.info = rs.ROBOTS[self.key]
        if self.info["policy"] == "stand":
            raise ValueError(f"{self.info['name']} has no walking policy here (PD stand only)")
        self.job = Path(plan["job"]) if plan.get("job") else None
        out.mkdir(parents=True, exist_ok=True)
        probe_spec, _ = rs.scene_spec(self.key)
        probe = rs.Robot(probe_spec.compile())
        pol = rs.POLICIES[self.info["policy"]](self.key, probe, (0.0, 0.0))
        lift, _ = rs.standing_offset(probe, pol.names, pol.default)
        mujoco.mj_forward(probe.m, probe.d)
        tops = [probe.d.geom_xpos[g][2] + probe.m.geom_rbound[g] for g in range(probe.m.ngeom) if probe.m.geom_bodyid[g] in probe.bodies]
        self.height = float(max(tops) + lift)
        radius, half_width = rs.footprint(probe)
        self.radius, self.half_width = radius + 0.05, half_width + 0.05
        self.heights = self.seen = self.known = self.ceiling = self.boxes = None
        self.x0 = self.y0 = self.floor_h = 0.0
        self.provenance = {"geometry": "flat plane"}
        if self.job is not None:
            grid = rs.scene_grid(self.job, out, round(self.height + rs.HEADROOM_M, 2))
            self.heights, self.x0, self.y0, self.floor_h = grid["heights"], grid["x0"], grid["y0"], grid["floor_h"]
            self.seen, self.known, self.ceiling, self.boxes = grid["seen"], grid["known"], grid["ceiling"], grid["boxes"]
            self.provenance = grid["provenance"]
            rs.write_hfield(out / "scene.hfield", self.heights)
        spec, self.mjcf = rs.scene_spec(self.key, self.heights, self.x0, self.y0,
                                        (out / "scene.hfield").resolve() if self.heights is not None else None, boxes=self.boxes)
        self.objects = self._add_objects(spec, plan.get("objects") or [])
        self.plan_heights = self._paint_props()
        (out / "scene.xml").write_text(spec.to_xml())
        self.robot = rs.Robot(spec.compile())
        self.m, self.d = self.robot.m, self.robot.d
        self.policy = rs.POLICIES[self.info["policy"]](self.key, self.robot, (0.0, 0.0))
        self.m.opt.timestep = self.policy.physics_dt
        self.lift, self.feet = rs.standing_offset(self.robot, self.policy.names, self.policy.default)
        if any(not o["fixed"] for o in self.objects.values()):
            # Held objects: MuJoCo's soft friction creeps without the no-slip pass (robot_sim). Switched on only after
            # standing_offset, which parks the robot ~1 m under a scan's floor: with no-slip on, that forward crashed MuJoCo.
            self.m.opt.noslip_iterations = 10
        self.grippers = rs.Gripper(self.robot)
        self.opening = {side: 1.0 for side in self.grippers.sides}
        names = list(self.policy.names)
        self.arm = {}  # side -> (policy indices of its arm joints, their names); robot_sim.ARMS arms the policy drives
        for side in self.grippers.sides:
            want = rs.ARMS.get(self.key, {}).get(side, {}).get("joints") or []
            if want and all(n in names for n in want):
                self.arm[side] = (np.array([names.index(n) for n in want]), list(want))
        # Gravity compensation goes to torque motors only: a position servo (Galbot's arms) holds against gravity itself.
        self.arm_acts = {}
        for side, (_, names_) in self.arm.items():
            acts = [self.robot.act_joint.get(n) for n in names_]
            motors = all(a is not None and self.m.actuator_biastype[a] == mujoco.mjtBias.mjBIAS_NONE for a in acts)
            self.arm_acts[side] = (np.array(acts), self.robot.dadr(names_)) if motors else None
        self.arm_goal = {side: None for side in self.arm}  # IK joint targets being tracked, or None (policy / carry pose)
        self.arm_now = {}  # what the arm targets were last tick (for rate limiting)
        self.ik_data = mujoco.MjData(self.m)
        self.ik_last = {}  # side -> last IK answer (a seed for the next tick)
        self.head = None  # (yaw index, pitch index, their ranges, head link body) when the model has a neck
        if HEAD["yaw"] in names and HEAD["pitch"] in names:
            ranges = [self.m.jnt_range[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, HEAD[k])] for k in ("yaw", "pitch")]
            self.head = (names.index(HEAD["yaw"]), names.index(HEAD["pitch"]), ranges,
                         mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, HEAD["link"]))
        controller = getattr(self.policy, "controller", None)
        if controller is not None and self.arm:
            import torch

            observe = controller.update_state

            def update_state():  # the walking policy sees an IK-driven arm at its standing pose, still
                observe()
                for side, (idx, _) in self.arm.items():
                    if self.arm_goal[side] is not None:
                        controller.robot.data.joint_pos[idx] = torch.as_tensor(self.policy.default[idx], dtype=torch.float32)
                        controller.robot.data.joint_vel[idx] = 0.0

            controller.update_state = update_state
        for o in self.objects.values():
            if not o["fixed"]:
                b = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, o["body"])
                o["id"], o["qadr"], o["dadr"] = b, self.m.jnt_qposadr[self.m.body_jntadr[b]], self.m.jnt_dofadr[self.m.body_jntadr[b]]

    # ---- scene objects ---------------------------------------------------------------------------
    def support_top(self, x: float, y: float, below: float = math.inf) -> float:
        """Height (MuJoCo z, the floor at 0) of what an object at MuJoCo (x, y) rests on: the highest of the
        heightfield, an overhang box (a scanned table or desk top) or a prop added before it, among those whose top
        is at or below `below` (a lower shelf under a desk)."""
        top = rs.terrain_z(self.heights, self.x0, self.y0, x, y, radius=0.0) if self.heights is not None else 0.0
        for bx, by, bz, hx, hy, hz in (self.boxes if self.boxes is not None else ()):
            if abs(x - bx) <= hx and abs(y - by) <= hy and bz - hz < self.height and bz + hz <= below:
                top = max(top, float(bz + hz))
        for o in getattr(self, "_props", []):
            if self._inside(o, x, y) and o["center_mj"][2] + o["half"][2] <= below:
                top = max(top, float(o["center_mj"][2] + o["half"][2]))
        return top

    @staticmethod
    def _inside(o, x, y, margin: float = 0.0) -> bool:
        """MuJoCo (x, y) inside prop o's footprint, turned by its yaw, grown by `margin`."""
        yaw = o.get("yaw", 0.0)
        dx, dy = x - o["center_mj"][0], y - o["center_mj"][1]
        u, v = math.cos(yaw) * dx + math.sin(yaw) * dy, -math.sin(yaw) * dx + math.cos(yaw) * dy
        return abs(u) <= o["half"][0] + margin and abs(v) <= o["half"][1] + margin

    def resting_on(self, name) -> str | None:
        """What movable object `name` rests on now: a prop (centre over its footprint, lowest point within 2 cm of
        its top), "floor", or None (held, in the air, or propped on something else)."""
        o = self.objects[name]
        pos = self.object_pos(name)
        if any(self.opening[side] < 0.5 and np.linalg.norm(pos - self.d.site_xpos[self.site(side)]) < 0.05 for side in self.grippers.sides):
            return None  # still in a closed gripper, even if it touches a table
        bottom = pos[2] - float(np.abs(self.d.xmat[o["id"]].reshape(3, 3)[2]) @ o["half"])  # tipped boxes too
        for prop in self._props:
            if self._inside(prop, pos[0], pos[1]) and abs(bottom - (prop["center_mj"][2] + prop["half"][2])) < 0.02:
                return prop["name"]
        ground = rs.terrain_z(self.heights, self.x0, self.y0, pos[0], pos[1], radius=0.0) if self.heights is not None else 0.0
        if abs(bottom - ground) >= 0.03:
            return None
        return "floor" if ground < rs.STEP_M else "scan"  # "scan": a raised surface of the capture (a counter, a sill)

    def stacked_on(self, upper: str, lower: str) -> bool:
        """Prop `upper` stands on prop `lower` (its centre over lower's footprint, its bottom on lower's top)."""
        a, b = self.objects[upper], self.objects[lower]
        return a["fixed"] and b["fixed"] and self._inside(b, *a["center_mj"][:2]) and \
            abs(a["center_mj"][2] - a["half"][2] - (b["center_mj"][2] + b["half"][2])) < 0.02

    def _paint_props(self):
        """The heightfield with every prop's footprint raised to its top, for plan_path: props are not in the scan,
        and a planner blind to them walked T2 into a table and held it there for 2 min."""
        if self.heights is None:
            return None
        heights = self.heights.copy()
        rows, cols = np.indices(heights.shape)
        xs, ys = self.x0 + cols * rs.CELL_M, self.y0 + rows * rs.CELL_M
        for o in self._props:
            c, half, yaw = o["center_mj"], o["half"], o.get("yaw", 0.0)
            dx, dy = xs - c[0], ys - c[1]
            u, v = math.cos(yaw) * dx + math.sin(yaw) * dy, -math.sin(yaw) * dx + math.cos(yaw) * dy
            inside = (np.abs(u) <= half[0]) & (np.abs(v) <= half[1])
            heights[inside] = np.maximum(heights[inside], c[2] + half[2])
        return heights

    def _add_objects(self, spec, items) -> dict:
        mj = self.mj
        objects, self._props = {}, []
        for item in items:
            name = item["name"]
            half = np.asarray(item.get("size", [0.04, 0.04, 0.06]), float) / 2
            kind, asset = item.get("kind"), None
            if item.get("asset") and kind != "table":  # an office object at its real size (assets.CATALOGUE)
                import assets

                path, source = assets.find(item["asset"], self.job)
                longest = float(item.get("longest_m") or assets.CATALOGUE.get(kind, {}).get("longest_m") or 0)
                if longest <= 0:
                    raise ValueError(f"object {name}: a generated object needs its real size (longest_m, or a kind from assets.CATALOGUE)")
                about = assets.CATALOGUE.get(kind, {})
                local, half = assets.body_fit(assets.load(str(path)), longest, about.get("lie_flat", False))
                asset = {**source, "glb": str(path), "kind": kind, "longest_m": longest, "local_mj": np.round(local, 6).tolist(),
                         "collision": "a box: the scaled mesh's bounds", **{k: about[k] for k in ("note", "fragile", "max_grip_n") if k in about}}
            if item.get("on"):
                base = objects[item["on"]]
                xy = to_mj_xy(resolve(self.job, item["at"], objects), self.floor_h) if item.get("at") is not None else base["center_mj"][:2]
            else:
                xy = to_mj_xy(resolve(self.job, item["at"], objects), self.floor_h)
            z = self.support_top(*xy) + half[2]
            yaw = float(item.get("yaw", 0.0))
            center = np.array([xy[0], xy[1], z])
            if item.get("fixed"):
                # A "table" is a 4 cm top on four 4 cm legs (feet and knees fit under its edge, as at a real one);
                # anything else is a solid box.
                quat = rs.yaw_quat(yaw)
                c, s_ = math.cos(yaw), math.sin(yaw)
                parts = [(center, half)]
                if item.get("kind") == "table":
                    top_half = np.array([half[0], half[1], 0.02])
                    leg_half = np.array([0.02, 0.02, half[2] - 0.02])
                    parts = [(center + [0, 0, half[2] - 0.02], top_half)]
                    for sx in (-1, 1):
                        for sy in (-1, 1):
                            lx, ly = sx * (half[0] - 0.05), sy * (half[1] - 0.05)
                            parts.append((center + [c * lx - s_ * ly, s_ * lx + c * ly, -0.02], leg_half))
                for k, (pos, size) in enumerate(parts):
                    spec.worldbody.add_geom(name=f"prop_{name}_{k}", type=mj.mjtGeom.mjGEOM_BOX, size=size.tolist(), pos=pos.tolist(),
                                            quat=quat.tolist(), contype=1 | rs.SCENE_BIT, conaffinity=1 | rs.OBJECT_BIT, rgba=PROP_COLOR)
                o = {"name": name, "fixed": True, "half": half, "center_mj": center, "kind": item.get("kind", "box"), "yaw": yaw,
                     # what robot_camera draws: each part's centre (Augur), half sizes (MuJoCo axes) and yaw about up
                     "parts_augur": [{"center": rs.to_augur(pos, self.floor_h).round(4).tolist(), "half_mj": size.round(4).tolist(),
                                      "yaw": yaw} for pos, size in parts]}
                if asset is not None:  # an office prop: its box is its collision, the mesh is drawn turned with it
                    turn = np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])  # yaw about +Y (Augur) = about +Z (MuJoCo)
                    m = np.eye(4)  # GLB -> body (local) -> Augur world, the body standing at `center` turned by yaw
                    m[:3, :3] = turn @ MJ_TO_AUGUR @ local[:3, :3]
                    m[:3, 3] = turn @ MJ_TO_AUGUR @ local[:3, 3] + rs.to_augur(center, self.floor_h)
                    o["asset"] = {**asset, "transform_augur": np.round(m, 6).tolist()}
                elif item.get("asset"):  # a generated table, drawn at this size; the boxes above stay its collision
                    import assets

                    path, source = assets.find(item["asset"], self.job)
                    fit = assets.load(str(path))
                    if fit["flat_top"] < 0.8:  # its collision is a full rectangle: parts would float over a round or rimmed top
                        raise ValueError(f"object {name}: asset {item['asset']} is not a flat-topped table (flat top over "
                                         f"{fit['flat_top']:.0%} of its footprint)")
                    m = assets.matrix(fit, 2 * half, rs.to_augur(np.r_[xy, z - half[2]], self.floor_h), yaw)
                    o["asset"] = {**source, "glb": str(path), "transform_augur": np.round(m, 6).tolist(),
                                  "scale_xyz": np.round(np.linalg.norm(m[:3, :3], axis=0), 4).tolist(),
                                  "top_y_glb": round(fit["top_y"], 4), "flat_top": round(fit["flat_top"], 3),
                                  "collision": "boxes at the plan's size (a table: 4 cm top, four legs); the asset is only drawn"}
                self._props.append(o)
            else:
                default_kg = __import__("assets").CATALOGUE.get(kind, {}).get("mass_kg", 0.2) if asset is not None else 0.2
                mass = float(item.get("mass", default_kg))
                color = [float(c) for c in item.get("color", OBJECT_COLOR[:3])]
                if len(color) != 3 or not all(0 <= c <= 1 for c in color):
                    raise ValueError(f"object {name}: color is [r, g, b], 0-1")
                body = spec.worldbody.add_body(name=f"augur_obj_{name}", pos=(center + [0, 0, 0.002]).tolist(), quat=rs.yaw_quat(yaw).tolist())
                body.add_freejoint()
                rs._box_inertial(body, half, [0, 0, 0], mass)
                body.add_geom(type=mj.mjtGeom.mjGEOM_BOX, size=half.tolist(), contype=1 | rs.OBJECT_BIT, conaffinity=1 | rs.OBJECT_BIT,
                              density=0, condim=4, friction=[1.0, 0.02, 0.0001], rgba=[*color, 1])
                o = {"name": name, "fixed": False, "half": half, "center_mj": center, "mass": mass, "body": f"augur_obj_{name}",
                     "color": color, **({"kind": kind, "asset": asset} if asset is not None else {})}
            o["center_augur"] = rs.to_augur(center, self.floor_h).tolist()
            o["size"] = (2 * half).tolist()
            objects[name] = o
        return objects

    # ---- helpers -----------------------------------------------------------------------------------
    def root(self):
        return self.d.qpos[self.robot.q0:self.robot.q0 + 7]

    def object_pos(self, name) -> np.ndarray:
        o = self.objects[name]
        return o["center_mj"] if o["fixed"] else self.d.xpos[o["id"]].copy()

    def site(self, side) -> int:
        return self.grippers.sides[side][2]

    def solve_arm(self, side, target, approach, iters: int = 40, damping: float = 0.05, closing=None, closing_signed: bool = False):
        """Arm joint positions (policy order of the 7 arm joints) that put `side`'s grasp point at MuJoCo
        `target` with its approach axis along `approach` (and, given `closing`, the pads closing along it, either
        way round, or that way round with closing_signed: a hand's palmar side), from the current pose; and the
        residual (m)."""
        closing = None if closing is None else np.asarray(closing, float) / np.linalg.norm(closing)
        mj, m, ik = self.mj, self.m, self.ik_data
        idx, names = self.arm[side]
        qadr, dadr = self.robot.qadr(names), self.robot.dadr(names)
        lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in names]].T
        site = self.site(side)
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        approach = approach / np.linalg.norm(approach)
        # Several starts: from the arm as it is (mid-swing, it can sit in a bad branch), from its standing pose,
        # and from the last answer; the best one wins.
        seeds = [self.d.qpos[qadr].copy(), self.policy.default[idx].copy()]
        if side in self.ik_last:
            seeds.append(self.ik_last[side])
        best = None
        for seed in seeds:
            ik.qpos[:] = self.d.qpos
            ik.qpos[qadr] = seed
            for _ in range(iters):
                mj.mj_kinematics(m, ik)
                mj.mj_comPos(m, ik)
                err_p = target - ik.site_xpos[site]
                frame = ik.site_xmat[site].reshape(3, 3)
                z = frame[:, 2]
                err_r = np.cross(z, approach)
                if z @ approach < 0:  # facing away: the cross product shrinks to 0 at 180 deg, so turn about an axis across z
                    across = np.cross(z, [1.0, 0, 0] if abs(z[0]) < 0.9 else [0, 1.0, 0])
                    err_r = err_r + across / np.linalg.norm(across)
                if closing is not None:  # the pads close along the site's +Y (robot_sim.add_grippers)
                    err_r = err_r + np.cross(frame[:, 1], closing if closing_signed or frame[:, 1] @ closing >= 0 else -closing)
                    if closing_signed and frame[:, 1] @ closing < 0:  # facing away: turn about the approach axis, the shorter way
                        err_r = err_r + z * (1.0 if np.cross(frame[:, 1], closing) @ z >= 0 else -1.0)
                if np.linalg.norm(err_p) < 1e-3 and np.linalg.norm(err_r) < 1e-2:
                    break
                mj.mj_jacSite(m, ik, jacp, jacr, site)
                J = np.vstack([jacp[:, dadr], 0.3 * jacr[:, dadr]])  # orientation weighted: position first
                e = np.r_[err_p, 0.3 * err_r]
                dq = J.T @ np.linalg.solve(J @ J.T + damping ** 2 * np.eye(6), e)
                ik.qpos[qadr] = np.clip(ik.qpos[qadr] + dq, lo, hi)
            mj.mj_kinematics(m, ik)
            residual = float(np.linalg.norm(target - ik.site_xpos[site]))
            if best is None or residual < best[1]:
                best = (ik.qpos[qadr].copy(), residual)
            if residual < 2e-3:
                break
        self.ik_last[side] = best[0]
        return best

    def reach_at(self, side) -> np.ndarray | None:
        """Where `side`'s hand takes an object from above, in the root frame (ahead, left; m): robot_sim.ARMS."""
        spot = rs.ARMS.get(self.key, {}).get(side, {}).get("reach_at")
        return None if spot is None else np.asarray(spot, float)

    def reach_height_ok(self, side, z: float) -> str | None:
        """None if a top-down grasp point z m above the floor is within the heights `side`'s reach spot was measured
        for (robot_sim.ARMS reach_z, 5 cm either side); else why not."""
        low, high = rs.ARMS.get(self.key, {}).get(side, {}).get("reach_z") or (-math.inf, math.inf)
        if low - 0.05 <= z <= high + 0.05:
            return None
        return (f"{self.info['name']} reaches down onto things only at {low:.2f}-{high:.2f} m (robot_sim.ARMS reach_z); "
                f"this grasp is at {z:.2f} m")

    def hand_reachable(self, side) -> bool:
        return side in self.arm and self.reach_at(side) is not None


def to_mj_xy(p, floor_h) -> np.ndarray:
    return rs.to_mj(np.asarray(p, float), floor_h)[:2]


# ---- the run ----------------------------------------------------------------------------------------
def run(plan, out: Path) -> dict:
    """Run `plan` (load_plan) into `out`: rollout.json (robot_sim's format plus objects and per-frame step /
    phase), outcome.json (per-step results), scene.xml. Returns the outcome."""
    started = time.time()
    plan = load_plan(plan)
    task = Task(plan, out)
    mj, m, d, robot, policy, grippers = task.mj, task.m, task.d, task.robot, task.policy, task.grippers
    seconds = float(plan.get("seconds", 60.0))
    if not 0 < seconds <= 600:  # ponytail: 10 min of 50 Hz rollout is ~100 MB of JSON; split longer tasks into episodes
        raise ValueError("seconds must be in (0, 600]")
    goal = plan.get("goal") or {}
    props = {o["name"] for o in task.objects.values() if o["fixed"]}
    for name, want in goal.items():
        if name not in task.objects or task.objects[name]["fixed"] or (want != "floor" and want not in props):
            raise ValueError(f"goal {name!r} -> {want!r}: a movable object -> a prop's name or \"floor\"")

    # Spawn: as robot_sim.simulate (clear floor near the asked point).
    where = plan.get("spawn")
    if where is None and task.job is not None:
        where = "route_start"
    spawn = resolve(task.job, where, task.objects) if where is not None else np.array([0.0, task.floor_h, 0.0])
    spawn_mj = rs.to_mj(spawn, task.floor_h)
    if task.heights is not None:
        spawn_mj[:2] = rs.clear_spawn(task.heights, task.x0, task.y0, *spawn_mj[:2], radius=task.radius, reach=2.0,
                                      known=task.known, ceiling=task.ceiling, height=task.height)
    yaw = float(plan.get("yaw", 0.0))
    ground = rs.terrain_z(task.heights, task.x0, task.y0, spawn_mj[0], spawn_mj[1])
    d.qpos[:] = m.qpos0
    d.qpos[robot.q0:robot.q0 + 7] = [spawn_mj[0], spawn_mj[1], ground + task.lift + 0.01, *rs.yaw_quat(yaw)]
    d.qpos[robot.qadr(policy.names)] = policy.default
    for side in grippers.sides:  # open; robot_sim's reset, where it has one, also sets linked joints (Galbot's own grippers)
        if hasattr(grippers, "reset"):
            grippers.reset(d, side, 1.0)
        else:
            act, q, _ = grippers.sides[side][:3]
            d.qpos[q] = d.ctrl[act] = GRIP_HALF
    d.qvel[:] = 0
    mj.mj_forward(m, d)

    dt = policy.physics_dt * policy.decimation
    state = {"t": -0.5, "cmd": [0.0, 0.0], "cmd_used": [0.0, 0.0, 0.0], "step": -1, "phase": "settle", "fell_at": None, "stopped": None}
    rec = {"frames": [], "q": [], "dq": [], "tau": [], "target": [], "base_vel": [], "command": [], "grip_open": [], "grip_width": [],
           "grip_force": [], "objects": [], "step": [], "phase": [], "arm_mode": [], "base_setpoint": [], "base_force": [], "base_saturated": []}
    movable = [o for o in task.objects.values() if not o["fixed"]]
    qa, da = robot.qadr(policy.names), robot.dadr(policy.names)

    def observe() -> dict:
        """The state now: a frame's observation, taken before the tick its action drives."""
        p = rs.to_augur(d.xpos[robot.bodies], task.floor_h)
        q = rs.quat_to_augur_xyzw(d.xquat[robot.bodies])
        v = d.qvel[robot.v0:robot.v0 + 6]
        now = grippers.state(d)
        return {"frames": np.round(np.concatenate([p, q], axis=1), 4).reshape(-1).tolist(),
                **{key: np.round(np.asarray(value, float), 4).tolist() for key, value in (("q", d.qpos[qa]), ("dq", d.qvel[da]), ("tau", d.qfrc_actuator[da]))},
                "base_vel": np.round(np.r_[v[0], v[2], -v[1], v[3:]], 4).tolist(),
                "grip_width": [round(now[s][0], 4) for s in grippers.sides], "grip_force": [round(now[s][1], 2) for s in grippers.sides],
                "objects": [np.round(np.r_[rs.to_augur(d.xpos[o["id"]], task.floor_h), rs.quat_to_augur_xyzw(d.xquat[o["id"]])], 4).tolist()
                            for o in movable]}

    def record(obs: dict):
        """One frame: `obs` (observe() before the tick) and the action that tick applied: the walking command as the
        policy received it (clamped), the joint targets, the gripper openings, and who drove each arm."""
        for key, value in obs.items():
            rec[key].append(value)
        rec["target"].append(np.round(np.asarray(policy.targets, float), 4).tolist())
        rec["command"].append([round(float(v), 4) for v in state["cmd_used"]])
        rec["grip_open"].append([round(task.opening[s], 3) for s in grippers.sides])
        rec["arm_mode"].append([("ik" if task.arm_goal[s] is not None else "carry" if task.opening[s] < 0.5 else "policy") if s in task.arm else "fixed"
                                for s in grippers.sides])
        if hasattr(policy, "applied"):  # a wheeled base (robot_sim.BasePolicy): what drove it this tick
            rec["base_setpoint"].append(np.round(np.asarray(policy.setpoint, float), 4).tolist())
            rec["base_force"].append(np.round(np.asarray(policy.applied, float), 3).tolist())
            rec["base_saturated"].append(bool(policy.saturated))
        rec["step"].append(state["step"])
        rec["phase"].append(state["phase"])

    def physics(policy_on: bool):
        used = policy.set_cmd(*state["cmd"])  # [forward, left, turn] as clamped by the policy's limits
        state["cmd_used"] = [used[0], used[2], used[1]]  # recorded as [forward m/s, turn rad/s, left m/s]
        if policy_on:
            policy.step()
        for side, (idx, _) in task.arm.items():  # IK arm targets, rate-limited; else the carry pose when closed
            goal = task.arm_goal[side]
            if goal is not None:
                now = task.arm_now.get(side, np.asarray(policy.targets, float)[idx] if policy_on else policy.default[idx])
                now = now + np.clip(goal - now, -JOINT_RATE * dt, JOINT_RATE * dt)
                task.arm_now[side] = now
                policy.targets[idx] = now
            else:
                task.arm_now.pop(side, None)
                if task.opening[side] < 0.5:
                    policy.targets[idx] = policy.default[idx]
        if task.head is not None and policy_on:  # look at state["look"] (a MuJoCo point), else straight ahead
            iy, ip, (ry, rp), link = task.head
            goal = policy.default[[iy, ip]].astype(float)
            if state.get("look") is not None:
                r = task.root()
                yaw = rs.root_yaw(r[3:7])
                dx, dy, dz = state["look"] - d.xpos[link]
                fwd, left = math.cos(yaw) * dx + math.sin(yaw) * dy, -math.sin(yaw) * dx + math.cos(yaw) * dy
                down = math.atan2(-dz, math.hypot(fwd, left)) - math.radians(HEAD["camera_pitch_deg"])
                goal = np.array([np.clip(math.atan2(left, fwd), *ry), np.clip(down, *rp)])  # +pitch is nose down
            now = task.head_now if hasattr(task, "head_now") else np.asarray(policy.targets, float)[[iy, ip]]
            task.head_now = now + np.clip(goal - now, -HEAD_RATE * dt, HEAD_RATE * dt)
            policy.targets[iy], policy.targets[ip] = task.head_now
        grippers.set(d, task.opening, dt)
        reaching = [task.arm_acts[side] for side in task.arm if task.arm_goal[side] is not None and task.arm_acts[side] is not None]
        for _ in range(policy.decimation):
            if policy_on:
                policy.torque()
                # Gravity compensation on an arm under IK: the policy's PD alone let T2's arm sag ~4 cm below its
                # target, so the pads closed beside the box. Real arms run this feed-forward too.
                for acts, dofs in reaching:
                    d.ctrl[acts] = np.clip(d.ctrl[acts] + d.qfrc_bias[dofs], -robot.limit[acts], robot.limit[acts])
            else:
                robot.pd(policy.names, policy.default, policy.kp, policy.kd, getattr(policy, "effort", None))
                if hasattr(policy, "brake"):  # a wheeled base holds still while it settles (robot_sim.simulate does too)
                    policy.brake()
            mj.mj_step(m, d)
        if d.warning[mj.mjtWarning.mjWARN_BADQACC].number or not (np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()):
            state["stopped"] = "diverged"
            return
        r = task.root()
        under = rs.terrain_z(task.heights, task.x0, task.y0, r[0], r[1], radius=0.0)
        upright = 1 - 2 * (r[4] ** 2 + r[5] ** 2)
        if state["fell_at"] is None and (r[2] - under < 0.5 * task.lift or upright < 0.5):
            state["fell_at"] = round(state["t"], 2)
        if task.heights is not None and not rs.on_grid(task.heights, task.x0, task.y0, r[0], r[1]):
            state["stopped"] = "left_scene"
        elif task.known is not None and not rs._patch(task.known, task.x0, task.y0, r[0], r[1], rs.CELL_M, 0.0).all():
            state["stopped"] = "unscanned"  # walked off the capture onto floor nobody scanned (robot_sim.simulate's rule)

    for _ in range(int(round(0.5 / dt))):  # settle at the default pose
        physics(False)
        state["t"] += dt
    state["t"] = 0.0
    policy.start()

    steps = plan.get("steps") or []
    results = []
    controller = Controller(task, state)
    deadline = int(round(seconds / dt))
    tick = 0
    for n, step in enumerate(steps):
        state["step"] = n
        result = {"step": step, "started_s": round(state["t"], 2)}
        try:
            gen = controller.run_step(step)
            while True:
                next(gen)  # the controller sets this tick's command from the state now
                obs = observe()
                physics(True)
                if state["stopped"] == "diverged":  # MuJoCo reset the state: that is not a frame
                    raise StepFailed("diverged")
                record(obs)
                state["t"] += dt
                tick += 1
                if state["stopped"] or state["fell_at"] is not None:
                    raise StepFailed(state["stopped"] or "fell")
                if tick >= deadline:
                    raise StepFailed("out_of_time")
        except StopIteration as done:
            result.update({"ok": True, **(done.value or {})})
        except StepFailed as why:
            result.update({"ok": False, "reason": str(why)})
        except PlanError as why:  # a plan the world cannot serve (unknown place, malformed step)
            result.update({"ok": False, "reason": f"plan: {why}"})
        except Exception as why:  # numerics or a bug: still an outcome, with the error as its reason
            result.update({"ok": False, "reason": f"error: {type(why).__name__}: {why}"})
        result["ended_s"] = round(state["t"], 2)
        results.append(result)
        if not result["ok"]:
            break
    # One more second standing, so the end state is settled and visible.
    state["cmd"], state["phase"] = [0.0, 0.0], "end"
    for _ in range(int(round(1.0 / dt))):
        if state["stopped"]:
            break
        obs = observe()
        physics(True)
        if state["stopped"] == "diverged":
            break
        record(obs)
        state["t"] += dt

    resting = {o["name"]: task.resting_on(o["name"]) for o in movable}
    goals = {name: {"want": want, "on": resting[name], "ok": resting[name] == want} for name, want in goal.items()}
    success = bool(results) and all(r["ok"] for r in results) and len(results) == len(steps) and state["fell_at"] is None \
        and all(g["ok"] for g in goals.values())
    outcome = {
        "schema": "augur.robot-task-outcome.v1",
        "robot": task.key, "robot_name": task.info["name"], "policy": policy.source, "licence": task.info["licence"],
        "success": success, "steps": results, "steps_planned": len(steps), "resting_on": resting, "goal": goals or None,
        "fell": state["fell_at"] is not None, "fell_at_s": state["fell_at"], "stopped": state["stopped"],
        "ended_at_s": round(state["t"], 2),
        "objects": [{k: v for k, v in o.items() if k in ("name", "fixed", "kind", "size", "mass", "color", "yaw", "center_augur",
                                                          "parts_augur", "asset")}
                    for o in task.objects.values()],
        "spawn_augur": rs.to_augur(np.r_[spawn_mj[:2], ground], task.floor_h).round(3).tolist(), "yaw_rad": yaw,
        "scene": {**task.provenance, "floor_height_m": task.floor_h, "source_job": None if task.job is None else task.job.name,
                  "props": [o["name"] for o in task.objects.values() if o["fixed"]],
                  "props_note": "props (fixed boxes, or generated assets drawn over them) and objects are added to the scan; "
                                "they are not in the capture"},
        "controller": "scripted: A* + heading steer on the walking policy; damped least-squares arm IK; gripper open/close",
        **({"base": policy.info()} if hasattr(policy, "info") else {}),
        "gripper": None if not hasattr(rs, "gripper_info") or not grippers.sides else {
            **(rs.gripper_info(task.key, grippers) or {}),
            "force_cap": "per pick: steps[].grip_cap_n is the servo force limit asked, N per pad (per jaw on a maker's gripper, "
                         "through its measured pad force per N m: approximate), set for a crushable object (assets.CATALOGUE "
                         "max_grip_n), None for the model's own limit; steps[].grip_force_n is the force_n column read after the "
                         "lift: on a maker's gripper a contact force, which can exceed the cap (the jaws also carry the object's "
                         "weight and inertia, and the servo joint's friction holds)"},
        "sim": {"physics_dt_s": float(m.opt.timestep), "policy_dt_s": dt, "decimation": int(policy.decimation),
                "noslip_iterations": int(m.opt.noslip_iterations),
                "frame": "each rollout frame is the state before a policy tick, with the action that tick applied: the walking "
                         "command as the policy received it (clamped), the joint targets and the gripper openings",
                "aids": ["while IK drives an arm, the walking policy observes that arm at its standing pose (not where it is)",
                         "gravity compensation (qfrc_bias) is added to the PD torque of an arm under IK, so joint targets alone "
                         "do not reproduce its motion",
                         "a closed gripper with no IK holds its arm's shoulder and elbow at the standing pose (carry pose)",
                         "rollout arm_mode says per frame and side who drove the arm: policy, ik, carry, or fixed (no arm joints)",
                         "no-slip solver iterations while objects can be held (MuJoCo's soft friction creeps)"]},
        "synthetic": True, "simulator": f"MuJoCo {mj.__version__}", "runtime_s": round(time.time() - started, 1),
    }
    rollout = {"schema": rs.SCHEMA, "fps": round(1 / dt), "frame": "augur world: metres, +Y up (same as the job's scene)",
               "pose": "[x, y, z, qx, qy, qz, qw] per body, world frame", "robot": task.key,
               "bodies": [mj.mj_id2name(m, mj.mjtObj.mjOBJ_BODY, b) for b in robot.bodies], "frames": rec["frames"],
               "joints": {"names": list(policy.names), "policy_commanded": list(policy.commanded),
                          "units": {"q": "rad", "dq": "rad/s", "tau": "N m", "target": "rad"},
                          "q": rec["q"], "dq": rec["dq"], "tau": rec["tau"], "target": rec["target"]},
               "base_velocity": rec["base_vel"], "command": rec["command"],
               "command_units": "[forward m/s, turn rad/s, left m/s], as the walking policy received it (clamped to its limits)",
               "gripper": {"sides": list(grippers.sides), "open_target_0_1": rec["grip_open"], "width_m": rec["grip_width"],
                           "force_n": rec["grip_force"], "arm_mode": rec["arm_mode"]},
               "objects": {"names": [o["name"] for o in movable], "pose": "[x, y, z, qx, qy, qz, qw] per object", "frames": rec["objects"]},
               "step": rec["step"], "phase": rec["phase"], "outcome": outcome,
               # robot_sim's shape (column-wise, one entry per frame); None for robots without a wheeled base
               "base_actuation": {"setpoint": rec["base_setpoint"], "force_torque": rec["base_force"], "saturated": rec["base_saturated"],
                                  "frame": "setpoint: base frame; force: MuJoCo world x, y at the root",
                                  "units": "setpoint m/s, m/s, rad/s; force N; torque N m"} if rec["base_setpoint"] else None}
    (out / "rollout.json").write_text(json.dumps(rollout, separators=(",", ":"), allow_nan=False))
    (out / "outcome.json").write_text(json.dumps(outcome, indent=2, allow_nan=False))
    return outcome


GRIP_HALF = rs.GRIP_OPEN_M / 2


class Controller:
    """Step controllers as generators: each yields once per policy tick, after setting state["cmd"],
    task.opening and task.arm_goal; returning ends the step (its value goes into the step's result)."""

    def __init__(self, task: Task, state: dict):
        self.task, self.state = task, state

    def run_step(self, step: dict):
        kinds = [k for k in ("go", "face", "pick", "place", "release", "grip", "wait") if k in step]
        if len(kinds) != 1:
            raise PlanError(f"a step has exactly one of go / face / pick / place / release / grip / wait: {step}")
        return getattr(self, kinds[0])(step)

    # walking ---------------------------------------------------------------------------------------
    def go(self, step, target_mj=None, stop_m: float | None = None, near_m: float = 0.0, straight: bool = False):
        """Walk to a point (A* over the scan with props painted in, then heading steer; `straight`: no planning, the
        last leg of a table approach). A walk that stops getting closer fails as stuck, unless it is already within
        near_m (a stance at a table its body cannot reach): returns {"walk": "reached"}, or "blocked" for that (a go
        step's result carries it)."""
        t, s = self.task, self.state
        s["phase"] = "walk"
        goal = target_mj if target_mj is not None else to_mj_xy(resolve(t.job, step["go"], t.objects), t.floor_h)
        speed = float(step.get("speed", 0.4))
        stop = stop_m if stop_m is not None else float(step.get("stop_m", rs.GOAL_M))
        start = t.root()[:2].copy()
        route = rs.plan_path(t.plan_heights, t.x0, t.y0, start, goal, t.seen, radius=t.half_width, known=t.known,
                             ceiling=t.ceiling, height=t.height) if t.heights is not None and not straight else [start, goal]
        if route is None:
            raise StepFailed("no_path")
        route = [np.asarray(p, float) for p in route]
        if self._open(goal):  # the planner may snap a goal next to an obstacle; the last leg goes straight to an open one
            route[-1] = np.asarray(goal, float)
        else:  # a goal in a wall or a prop (a place picked on a door): stop where the planner could get to
            goal = np.asarray(route[-1], float)
        best, best_tick, tick = math.inf, 0, 0
        while True:
            r = t.root()
            left = math.hypot(*(route[-1] - r[:2]))
            if left < stop:
                return {"walk": "reached"}
            tick += 1
            if left < best - 0.05:
                best, best_tick = left, tick
            elif tick - best_tick > STUCK_S * FPS:  # walking, but no closer for STUCK_S: pushing on something
                if left < near_m:
                    return {"walk": "blocked", "short_m": round(left, 3)}
                raise StepFailed(f"stuck ({left:.2f} m from the goal, no closer for {STUCK_S:.0f} s)")
            while len(route) > 1 and math.hypot(*(route[0] - r[:2])) < rs.LOOK_M:
                route.pop(0)
            cruise = speed if left > 0.6 else max(0.15, speed * left / 0.6)  # slow down for the last 60 cm
            s["cmd"] = list(rs.steer(r[:2], rs.root_yaw(r[3:7]), route[0], cruise))
            yield
        s["cmd"] = [0.0, 0.0]
        for _ in range(int(0.6 * FPS)):  # stop and let the gait settle
            yield
        r = t.root()
        return {"stopped_m_from_goal": round(math.hypot(*(goal - r[:2])), 3)}

    def face(self, step, heading: float | None = None):
        t, s = self.task, self.state
        s["phase"] = "turn"
        if heading is None:
            target = to_mj_xy(resolve(t.job, step["face"], t.objects), t.floor_h)
            r = t.root()
            heading = math.atan2(target[1] - r[1], target[0] - r[0])
        for _ in range(int(8 * FPS)):
            r = t.root()
            err = (heading - rs.root_yaw(r[3:7]) + math.pi) % (2 * math.pi) - math.pi
            if abs(err) < math.radians(4):
                break
            s["cmd"] = [0.0, float(np.clip(1.5 * err, -0.8, 0.8))]
            yield
        else:
            raise StepFailed("could_not_turn")
        s["cmd"] = [0.0, 0.0]
        for _ in range(int(0.6 * FPS)):
            yield
        return {"heading_error_deg": round(math.degrees(abs((heading - rs.root_yaw(t.root()[3:7]) + math.pi) % (2 * math.pi) - math.pi)), 1)}

    # hands -----------------------------------------------------------------------------------------
    def grip(self, step):
        side, value = step.get("hand", "right"), float(step["grip"])
        self._need_gripper(side)
        self.state["phase"] = "close" if value < 0.5 else "open"
        self.task.opening[side] = value
        for _ in range(int(0.6 * FPS)):
            yield
        return {}

    def release(self, step):
        side = step["release"] if isinstance(step["release"], str) else step.get("hand", "right")
        self._need_gripper(side)
        self.state["phase"] = "open"
        self.task.opening[side] = 1.0
        for _ in range(int(0.8 * FPS)):
            yield
        return {}

    def wait(self, step):
        self.state["phase"] = "wait"
        self.state["cmd"] = [0.0, 0.0]
        for _ in range(int(float(step["wait"]) * FPS)):
            yield
        return {}

    def _need_gripper(self, side):
        if side not in self.task.grippers.sides:
            raise StepFailed(f"no {side} gripper on {self.task.info['name']}")

    def _need_arm(self, side):
        self._need_gripper(side)
        if side not in self.task.arm:
            raise StepFailed(f"{self.task.info['name']} cannot reach: its walking model has no arm joints to move "
                             f"(rigid upper body); it can carry and release, not pick or place")
        if not self.task.hand_reachable(side):
            raise StepFailed(f"{self.task.info['name']} cannot reach: its arm cannot point a gripper down at a table "
                             f"(no reach spot in robot_sim.ARMS); it can carry and release, not pick or place")

    def in_robot_frame(self, target_mj) -> np.ndarray:
        r = self.task.root()
        yaw = rs.root_yaw(r[3:7])
        dx, dy = target_mj[0] - r[0], target_mj[1] - r[1]
        return np.array([math.cos(yaw) * dx + math.sin(yaw) * dy, -math.sin(yaw) * dx + math.cos(yaw) * dy])

    def _open(self, xy) -> bool:
        """Open floor at MuJoCo xy: no prop within 10 cm, and on a scan no wall or step there (plan_heights) and seen."""
        t = self.task
        if any(t._inside(o, xy[0], xy[1], 0.1) for o in t._props):
            return False
        if t.plan_heights is None:
            return True
        r, c = int(round((xy[1] - t.y0) / rs.CELL_M)), int(round((xy[0] - t.x0) / rs.CELL_M))
        if not (0 <= r < t.plan_heights.shape[0] and 0 <= c < t.plan_heights.shape[1]) or (t.known is not None and not t.known[r, c]):
            return False
        return rs.terrain_z(t.plan_heights, t.x0, t.y0, xy[0], xy[1], radius=0.05) < rs.STEP_M

    def _heading_for(self, side, target_mj) -> float:
        """The heading to reach `target_mj` along: on a prop, square to the prop's nearest edge with open floor
        where the robot would stand (a table against a wall is reached from its open side, not from wherever the
        robot happens to be); elsewhere straight from the robot."""
        t = self.task
        r = t.root()
        direct = math.atan2(target_mj[1] - r[1], target_mj[0] - r[0])
        prop = next((o for o in t._props if t._inside(o, *target_mj[:2])), None)
        if prop is None:
            return direct
        off = t.reach_at(side)
        c, s = math.cos(prop["yaw"]), math.sin(prop["yaw"])
        dx, dy = target_mj[0] - prop["center_mj"][0], target_mj[1] - prop["center_mj"][1]
        u, v = c * dx + s * dy, -s * dx + c * dy
        half = prop["half"]
        edges = [(half[0] - u, (c, s)), (half[0] + u, (-c, -s)), (half[1] - v, (-s, c)), (half[1] + v, (s, -c))]  # (distance, outward normal)
        for _, normal in sorted(edges, key=lambda e: e[0]):
            # Square to the edge first; else turned so the reach spot's direction points across the edge, for an arm
            # that reaches beside the body (H1-2's, at the hip), whose square stance would be inside the prop.
            inward = math.atan2(-normal[1], -normal[0])
            for heading in (inward, inward - math.atan2(off[1], off[0])):
                ch, sh = math.cos(heading), math.sin(heading)
                stand = target_mj[:2] - np.array([ch * off[0] - sh * off[1], sh * off[0] + ch * off[1]])
                if self._open(stand) and self._open(stand - 0.35 * np.array([ch, sh])):
                    return heading
        return direct

    def _approach(self, side, target_mj):
        """Walk to where `target_mj` sits at reach_at in the robot's frame and face along the approach; walk in
        again once if the stop is more than REWALK_M off."""
        t = self.task
        off = t.reach_at(side)
        for attempt in range(2):
            r = t.root()
            heading = self._heading_for(side, target_mj) if attempt == 0 else rs.root_yaw(r[3:7])
            c, s_ = math.cos(heading), math.sin(heading)
            stand = target_mj[:2] - np.array([c * off[0] - s_ * off[1], s_ * off[0] + c * off[1]])
            if attempt == 0:
                back = stand - 0.5 * np.array([c, s_])  # plan to 50 cm short, then the last leg straight in, slowly
                if math.hypot(*(back - r[:2])) > 0.3:
                    yield from self.go({"speed": 0.4}, target_mj=back, stop_m=0.15, near_m=0.3)  # a waypoint: near is enough
                # Square up on the spot, 50 cm out: the straight leg began 137 deg off once, and turning while walking
                # arced away from the table until the walk counted as stuck (the 12 cm gripper's hallway run).
                yield from self.face({}, heading=heading)
            # Straight in from the 50 cm stand-off, the heading set by the table edge (no planner detour). Blocked short
            # of the stance (a hanging hand on the table top: the 12 cm gripper's 15 cm palm, 2026-11-12), it stays:
            # walking in again only pushes the same hand into the same edge; _align and the step take it from there.
            how = yield from self.go({"speed": 0.25}, target_mj=stand, stop_m=STOP_M, near_m=0.45, straight=True)
            # face so that the target sits at reach_at's bearing, not straight ahead
            yield from self.face({}, heading=math.atan2(target_mj[1] - t.root()[1], target_mj[0] - t.root()[0]) - math.atan2(off[1], off[0]))
            rel = self.in_robot_frame(target_mj)
            if np.linalg.norm(rel - off) <= REWALK_M or how["walk"] == "blocked":
                break
        yield from self._align(side, target_mj)
        return self.in_robot_frame(target_mj)

    def _align(self, side, target_mj):
        """Side-step and creep (the walking policy's sideways and forward commands, heading held) until `target_mj`
        sits within ALIGN_TOL_M of reach_at in the robot's frame, for at most ALIGN_S: walking to a point and
        turning on the spot left T2 10-20 cm off, enough to put a part out of reach."""
        t, s = self.task, self.state
        off = t.reach_at(side)
        hold = rs.root_yaw(t.root()[3:7])
        for _ in range(3):  # a walking robot drifts a step after its command stops: check again once it has settled
            s["phase"] = "align"
            for _ in range(int(ALIGN_S * FPS)):
                err = self.in_robot_frame(target_mj) - off
                if np.hypot(*err) < ALIGN_TOL_M:
                    break
                v = np.clip(1.5 * err, -0.2, 0.2)
                v = np.where(np.abs(v) < 0.08, np.sign(err) * 0.08 * (np.abs(err) > ALIGN_TOL_M / 2), v)  # below ~0.08 m/s it barely steps
                turn = (hold - rs.root_yaw(t.root()[3:7]) + math.pi) % (2 * math.pi) - math.pi
                s["cmd"] = [float(v[0]), float(np.clip(1.5 * turn, -0.3, 0.3)), float(v[1])]
                yield
            s["cmd"] = [0.0, 0.0, 0.0]
            for _ in range(int(0.6 * FPS)):
                yield
            if np.hypot(*(self.in_robot_frame(target_mj) - off)) < 2 * ALIGN_TOL_M:
                break

    def _back_off(self):
        """Step back from the table before turning: a turn on the spot 30 cm from it hits it."""
        s = self.state
        s["phase"] = "back"
        s["cmd"] = [BACK_OFF[0], 0.0]
        for _ in range(int(BACK_OFF[1] * FPS)):
            yield
        s["cmd"] = [0.0, 0.0]
        for _ in range(int(0.5 * FPS)):
            yield

    def _via(self, above) -> np.ndarray:
        """A waypoint 20 cm in front of the body at `above`'s height and lateral offset: from a hanging hand, a
        straight line to `above` can clip a table edge, and straight up beside the shoulder is out of reach
        with the gripper pointing down (T2's reach map)."""
        r = self.task.root()
        yaw = rs.root_yaw(r[3:7])
        rel = self.in_robot_frame(above)
        x, y = min(0.20, rel[0]), rel[1]
        return np.array([r[0] + math.cos(yaw) * x - math.sin(yaw) * y, r[1] + math.sin(yaw) * x + math.cos(yaw) * y, above[2]])

    def _move_hand(self, side, start, end, approach, phase, closing=None):
        """Move the grasp point from `start` to `end` (MuJoCo) at HAND_SPEED with IK each tick."""
        t, s = self.task, self.state
        s["phase"] = phase
        steps = max(1, int(np.linalg.norm(end - start) / HAND_SPEED * FPS))
        residual = 0.0
        for k in range(1, steps + 1):
            goal, residual = t.solve_arm(side, start + (end - start) * k / steps, approach, closing=closing)
            t.arm_goal[side] = goal
            yield
        for _ in range(int(0.4 * FPS)):  # let the PD catch up
            goal, residual = t.solve_arm(side, end, approach, closing=closing)
            t.arm_goal[side] = goal
            yield
        if residual > REACH_TOL_M:
            rel = self.in_robot_frame(end)
            raise StepFailed(f"out_of_reach in {phase} ({residual:.3f} m short; hand target at {np.round(rel, 3).tolist()} m ahead/left "
                             f"of the robot, {end[2]:.2f} m high)")
        return residual

    def pick(self, step):
        t, s = self.task, self.state
        side, name = step.get("hand", "right"), step["pick"]
        self._need_arm(side)
        if name not in t.objects or t.objects[name]["fixed"]:
            raise StepFailed(f"no movable object {name!r}")
        o = t.objects[name]
        payload = (getattr(rs, "PAYLOAD_KG", {}).get(t.key) or {}).get("held") or PAYLOAD_KG
        if o["mass"] > payload:
            raise StepFailed(f"too heavy for the gripper: {o['mass']:g} kg, {t.info['name']} held {payload:g} kg in robot_sim's carry check")
        short = 0 if o["half"][0] <= o["half"][1] else 1  # the pads close across the object's narrow side
        opens = getattr(rs, "NATIVE_OPENING_M", {}).get(t.key, rs.GRIP_OPEN_M)  # the maker's gripper (Galbots), else Augur's
        if 2 * o["half"][short] > opens - 0.01:
            raise StepFailed(f"too wide for the gripper: {200 * o['half'][short]:.1f} cm across its narrow side, the pads open {100 * opens:.1f} cm")
        center0 = t.object_pos(name)
        tip = getattr(rs, "NATIVE_TIP_M", {}).get(t.key, GRIP_TIP_M)
        why = t.reach_height_ok(side, max(center0[2] + 0.01, t.support_top(*center0[:2]) + tip + 0.005))
        if why:
            raise StepFailed(f"out of reach: {why}")
        stance = yield from self._approach(side, t.object_pos(name))
        self.state["stance"] = stance
        down = -UP_MJ
        center = t.object_pos(name)
        closing = t.d.xmat[o["id"]].reshape(3, 3)[:, short] * [1, 1, 0]
        closing = closing if np.linalg.norm(closing) > 0.3 else None  # tipped over: leave the wrist free
        s["look"] = center
        t.opening[side] = 1.0
        hand = t.d.site_xpos[t.site(side)].copy()
        # The pads over the object's upper part, their tips (GRIP_TIP_M below the grasp point) clear of the table:
        # for a low object (a mouse, a pen) the grasp point rises above the object's middle.
        grasp = np.r_[center[:2], max(center[2] + 0.01, t.support_top(*center[:2]) + tip + 0.005)]
        # "fingertip": the table kept the pads from reaching the object's middle, so it is pinched by the tips
        how = "fingertip" if grasp[2] > center[2] + 0.01 else "pads"
        cap = (o.get("asset") or {}).get("max_grip_n")  # a crushable object (assets.CATALOGUE): grip no harder than about this
        if cap is not None and getattr(t.grippers, "jaws", None) and center[2] + o["half"][2] - 0.01 > grasp[2]:
            # A maker's linkage gripper holds a deep object on its inner knuckles, which a capped servo cannot
            # squeeze hard enough (the paper cup slid out at 10 N): take the object's top in the jaws instead.
            grasp[2], how = center[2] + o["half"][2] - 0.01, "top"
        above = np.r_[center[:2], max(center[2] + o["half"][2], grasp[2]) + 0.08]
        up = self._via(above)  # up and forward first: a hanging hand is below a table top
        yield from self._move_hand(side, hand, up, down, "reach")
        yield from self._move_hand(side, up, above, down, "reach", closing)
        yield from self._move_hand(side, above, grasp, down, "reach", closing)
        s["phase"] = "close"
        servo = t.grippers.limit_force(side, cap) if hasattr(t.grippers, "limit_force") else None  # None: the model's own limit
        t.opening[side] = 0.0
        for _ in range(int(0.8 * FPS)):
            t.arm_goal[side], _ = t.solve_arm(side, grasp, down, closing=closing)
            yield
        closed = float(np.linalg.norm(t.object_pos(name) - t.d.site_xpos[t.site(side)]))
        lifted = grasp + UP_MJ * 0.12
        yield from self._move_hand(side, grasp, lifted, down, "lift", closing)
        for _ in range(int(0.5 * FPS)):
            yield
        yield from self._back_off()
        s["look"] = None
        held = float(np.linalg.norm(t.object_pos(name) - t.d.site_xpos[t.site(side)]))
        # Slip relative to where the closed gripper had it: a fingertip pinch starts ~2.5 cm from the grasp point
        if held - closed > SLIP_M:
            raise StepFailed(f"not_held ({held:.3f} m from the grasp point after the lift, {closed:.3f} m when the gripper closed)")
        return {"object": name, "hand": side, "grasp": how, "gap_closed_m": round(closed, 4), "gap_m": round(held, 4),
                "slip_m": round(held - closed, 4), "grip_cap_n": cap, "servo_limit": None if cap is None or servo is None else round(servo, 3),
                "grip_force_n": round(float(t.grippers.state(t.d)[side][1]), 2),
                "stance_xy_m": np.round(stance, 3).tolist(),
                "lifted_m": round(float(t.object_pos(name)[2] - center[2]), 3)}

    def place(self, step):
        t, s = self.task, self.state
        side = step.get("hand", "right")
        self._need_arm(side)
        where = step["place"]
        below = math.inf
        if isinstance(where, str) and where in t.objects and t.objects[where]["fixed"]:
            target = t.objects[where]["center_mj"].copy()
        else:
            target = rs.to_mj(resolve(t.job, where, t.objects), t.floor_h)
            if target[2] > 0.1:  # a point above the floor: the highest surface at or below it (a shelf under a desk top)
                below = target[2] + 0.05
        held = [o for o in t.objects.values() if not o["fixed"] and np.linalg.norm(t.object_pos(o["name"]) - t.d.site_xpos[t.site(side)]) < 0.05]
        if not held:
            raise StepFailed(f"nothing in the {side} hand to put down")
        half_h = held[0]["half"][2]
        top = t.support_top(*target[:2], below=below)
        lift0 = float(t.d.site_xpos[t.site(side)][2] - t.object_pos(held[0]["name"])[2])
        why = t.reach_height_ok(side, top + half_h + 0.012 + max(lift0, 0.0))
        if why:
            raise StepFailed(f"out of reach: {why}")
        stance = yield from self._approach(side, np.r_[target[:2], top])
        self.state["stance"] = stance
        asked, prop = target.copy(), next((o for o in t._props if t._inside(o, *target[:2])), None)
        if prop is not None and np.linalg.norm(stance - t.reach_at(side)) > REACH_SLACK_M:
            # The walk stopped off the stance (turning on the spot moves a walking robot ~10 cm). Putting it down on
            # the same prop, where the hand reaches, beats failing out of reach; the result says how far it moved.
            r = t.root()
            yaw, off = rs.root_yaw(r[3:7]), t.reach_at(side)
            reach = r[:2] + np.array([math.cos(yaw) * off[0] - math.sin(yaw) * off[1], math.sin(yaw) * off[0] + math.cos(yaw) * off[1]])
            target = np.r_[self._on_prop(prop, reach, float(max(held[0]["half"][:2])) + 0.03), target[2]]
            top = t.support_top(*target[:2], below=below)
        down = -UP_MJ
        hand = t.d.site_xpos[t.site(side)].copy()
        # The object's centre just above the surface: the grasp point sits where the pick put it relative to that
        # centre (above it for a low object, so the fingertips cleared the table).
        lift = float(t.d.site_xpos[t.site(side)][2] - t.object_pos(held[0]["name"])[2])
        rest = np.r_[target[:2], top + half_h + 0.012 + max(lift, 0.0)]
        s["look"] = rest
        above = rest + UP_MJ * 0.08
        up = self._via(above)
        yield from self._move_hand(side, hand, up, down, "reach")
        yield from self._move_hand(side, up, above, down, "reach")
        yield from self._move_hand(side, above, rest, down, "place")
        s["phase"] = "open"
        t.opening[side] = 1.0
        for _ in range(int(0.8 * FPS)):
            t.arm_goal[side], _ = t.solve_arm(side, rest, down)
            yield
        yield from self._move_hand(side, rest, rest + UP_MJ * 0.12, down, "retract")
        # The arm keeps that pose while the robot steps back, and only then swings again: handed back over the
        # table, the swing knocked a just-placed part onto the floor.
        yield from self._back_off()
        t.arm_goal[side] = None  # back to the policy's arm (and its swing)
        for _ in range(int(0.8 * FPS)):
            yield
        s["look"] = None
        name = held[0]["name"]
        pos = t.object_pos(name)
        placed = {"object": name, "position_augur": rs.to_augur(pos, t.floor_h).round(3).tolist(),
                  "off_target_m": round(float(np.linalg.norm(pos[:2] - asked[:2])), 3),  # from the asked point
                  "moved_to_reach_m": round(float(np.linalg.norm(target[:2] - asked[:2])), 3),
                  "resting": bool(abs(pos[2] - (top + half_h)) < 0.02), "on": t.resting_on(name)}
        if prop is not None and placed["on"] != prop["name"] and not (placed["on"] in t.objects and t.stacked_on(placed["on"], prop["name"])):
            raise StepFailed(f"not placed: the {name} ended on {placed['on'] or 'nothing (held or in the air)'}, not the {prop['name']}")
        if prop is None and not (placed["resting"] and placed["off_target_m"] < 0.1):
            raise StepFailed(f"not placed: the {name} is {placed['off_target_m']:.2f} m from the asked spot, on {placed['on'] or 'nothing'}")
        return {"hand": side, "placed": placed, "stance_xy_m": np.round(stance, 3).tolist()}

    @staticmethod
    def _on_prop(prop, xy, margin: float) -> np.ndarray:
        """MuJoCo xy moved onto prop's top, at least `margin` inside its edges."""
        c, s = math.cos(prop["yaw"]), math.sin(prop["yaw"])
        dx, dy = xy[0] - prop["center_mj"][0], xy[1] - prop["center_mj"][1]
        u = float(np.clip(c * dx + s * dy, -prop["half"][0] + margin, prop["half"][0] - margin))
        v = float(np.clip(-s * dx + c * dy, -prop["half"][1] + margin, prop["half"][1] - margin))
        return np.array([prop["center_mj"][0] + c * u - s * v, prop["center_mj"][1] + s * u + c * v])


if __name__ == "__main__":
    import argparse
    import os
    import sys

    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("plan", type=Path, help="plan JSON (see the module docstring)")
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    print(json.dumps(run(a.plan, a.out), indent=2))
    sys.stdout.flush()
    os._exit(0)
