"""Self-check of local/t2_arm_gpu.py: its forward kinematics against MuJoCo (under 1 mm), and on a synthetic reachable
path it reaches with the axes on and no big steps. Needs MuJoCo, torch and the robot models.

    python local/test_t2_arm_gpu.py [cpu|cuda]   (cuda takes the GPU slot's flock; default cpu)
"""
import math
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import t2_arm_gpu as g  # noqa: E402
import worker_twin as wt  # noqa: E402


def fk_check(arms, dev) -> float:
    """Largest position error (m) of the arm site, every arm body and every finger body over random poses."""
    mj, m, ik, hand = arms.mj, arms.task.m, arms.task.ik_data, arms.hand
    rng, worst = np.random.default_rng(1), 0.0
    t = lambda x: torch.as_tensor(np.asarray(x, float), dtype=torch.float32, device=dev)  # noqa: E731
    for side in ("left", "right"):
        s = g.Side(arms, side, dev)
        lo, hi = s.chain.lo.cpu().numpy(), s.chain.hi.cpu().numpy()
        for _ in range(20):
            arms.yaw = rng.uniform(-0.5, 0.5)
            arms._lean(rng.uniform(0, 0.4))
            q = lo + (hi - lo) * rng.random(len(lo))
            ik.qpos[:] = arms.task.d.qpos
            ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
            mj.mj_kinematics(m, ik)
            r0, p0 = t(ik.xmat[s.base].reshape(1, 3, 3)), t(ik.xpos[s.base][None])
            rs, ps, _, _ = s.chain.fk(r0, p0, t(q[None]))
            x, f = s.site(rs, ps, t(s.site_p[None]))
            worst = max(worst, float(np.linalg.norm(x[0].cpu().numpy() - ik.site_xpos[arms.site[side]])))
            assert np.abs(f[0].cpu().numpy() - ik.site_xmat[arms.site[side]].reshape(3, 3)).max() < 1e-3
            # The hand model (whose shapes the overlap uses) posed the same way: its arm bodies where the chain's are.
            hd = arms.hand_d
            hd.qpos[:] = hand.qpos0
            hd.qpos[arms.copy[0]] = ik.qpos[arms.copy[1]]
            fingers = hand.jnt_qposadr[[j for j in range(hand.njnt) if "finger" in (mj.mj_id2name(hand, mj.mjtObj.mjOBJ_JOINT, j) or "")]]
            hd.qpos[fingers] = rng.uniform(-0.5, 1.2, len(fingers))
            mj.mj_kinematics(hand, hd)
            for i, b in enumerate(s.chain_bodies):
                hb = mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, mj.mj_id2name(m, mj.mjtObj.mjOBJ_BODY, b))
                worst = max(worst, float(np.linalg.norm(ps[0, i].cpu().numpy() - hd.xpos[hb])))
            # Fingers: each chain from its base body against the hand model.
            for f_ in range(1, 6):
                bodies = [mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_finger{f_}_link{k}") for k in range(1, 5)]
                c = g.Chain(mj, hand, bodies, dev)
                base = hand.body_parentid[bodies[0]]
                qf = hd.qpos[hand.jnt_qposadr[[hand.body_jntadr[b] for b in bodies]]]
                _, pf, _, _ = c.fk(t(hd.xmat[base].reshape(1, 3, 3)), t(hd.xpos[base][None]), t(qf[None]))
                worst = max(worst, float(np.abs(pf[0].cpu().numpy() - hd.xpos[bodies]).max()))
    return worst


def human_hand(arms, side: str, rng) -> dict:
    """A reachable worker hand: the Wuji hand's own joints (base, link3, link4, tip per finger) at random human finger
    angles (within the retarget's bounds, wt.finger_range, DIP coupled to PIP), in its palm frame (palm_axes: X, Y
    palmar, Z distal), worker metres. And those angles."""
    mj, hand, palm = arms.mj, arms.hand, arms.palm[side]
    d = mj.MjData(hand)
    q = []
    for f in range(1, 6):
        lo, hi = wt.finger_range(f, palm["fingers"][f]["range"])
        x = lo + (hi - lo) * rng.uniform(0.1, 0.7, 4)
        if f > 1:
            x[3] = wt.FINGER_COUPLE * x[2]
        q.append(x)
        d.qpos[palm["fingers"][f]["qadr"]] = q[-1]
    mj.mj_kinematics(hand, d)
    w = mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_wrist_roll_link")
    to_palm = lambda x: palm["axes"].T @ (d.xmat[w].reshape(3, 3).T @ (x - d.xpos[w]) - palm["origin"])  # noqa: E731
    out = {}
    for f, names in wt.HAND_CHAINS.items():
        links = palm["fingers"][f]["links"]
        tip = d.xpos[links[2]] + d.xmat[links[2]].reshape(3, 3) @ palm["fingers"][f]["tip"]
        for name, x in zip(names, [d.xpos[links[0]], d.xpos[links[1]], d.xpos[links[2]], tip]):
            out[name] = to_palm(x) * arms.scale
    return out


def synthetic(arms, dev) -> dict:
    """A smooth reachable path for each side (FK of a smooth joint path from the standing pose, the trunk leaned and
    turned on the right side), as requests; for the hand, reachable fingers, checked against T2Arms.fingers."""
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    reqs, rng, cpu_tips = [], np.random.default_rng(2), []
    for side in ("left", "right"):
        lean, yaw = (0.0, 0.0) if side == "left" else (0.25, 0.3)
        lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[side]]].T
        mid = np.clip(arms.rest[side] + np.array([-0.6, 0.3 if side == "left" else -0.3, 0, -0.5, 0, 0, 0]), lo, hi)
        for i in range(120):
            t = i / 30.0
            q = np.clip(mid + 0.35 * np.sin(np.array([1.0, 1.3, 0.7, 1.1, 0.9, 0.5, 0.6]) * t), lo, hi)
            arms.yaw = yaw
            arms._lean(lean)
            ik.qpos[:] = arms.task.d.qpos
            ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
            mj.mj_kinematics(m, ik)
            frame = ik.site_xmat[arms.site[side]].reshape(3, 3).copy()  # a copy: MuJoCo's array changes with the next pose
            target = ik.site_xpos[arms.site[side]] * arms.scale
            r = {"side": side, "t": t, "lean": lean, "yaw": yaw, "target_w": target, "axes_w": frame}
            if arms.tool == "hand":
                local = human_hand(arms, side, rng) if i % 10 == 0 else {}
                r["human"] = {n: target + frame @ x for n, x in local.items()}
                if local:
                    cpu_tips.append(arms.fingers(side, local)[1])
            else:
                r["open_0_1"] = 0.5 + 0.4 * math.sin(t)
            reqs.append(r)
    answers, info = g.solve(arms, reqs, device=dev.type)
    reach = np.mean([a["reach_error_m"] <= wt.T2_REACH_OK_M for a in answers])
    axes = np.mean([a["approach_error_deg"] <= 15 and a["closing_error_deg"] <= 15 for a in answers])
    steps = [np.abs(np.subtract(a["q"], b["q"])).max() for a, b, ra, rb in zip(answers[1:], answers, reqs[1:], reqs)
             if ra["side"] == rb["side"]]
    out = {"reach": reach, "axes": axes, "max_step": float(max(steps)), "inside_flagged": int(sum(a["target_inside_body"] for a in answers)),
           "info": info}
    if arms.tool == "hand":  # the same fingertip misses as the cpu solver's fingers, to 1 mm
        gpu_tips = [a["finger_tip_miss_m"] for a, r in zip(answers, reqs) if r["human"]]
        out["finger_tip_worse_than_cpu_m"] = max(gpu[f] - cpu[int(f)] for gpu, cpu in zip(gpu_tips, cpu_tips) for f in gpu)
        out["finger_tip_max_m"] = max(x for gpu in gpu_tips for x in gpu.values())
    return out


def branch_hold(arms, dev) -> dict:
    """The elbow's redundancy: a slow reach of the right arm with the elbow low (FK of a joint path), unseen for 1 s in
    the middle. Every target is reachable on other branches too (the random starts find them); the answers must keep
    one branch: no step over ARM_BRANCH_RAD, across the gap included, and the elbow's swivel near the true one."""
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    side, lean, yaw = "right", 0.2, 0.0
    lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[side]]].T
    home = np.clip(np.array([-0.7, 1.0, 0.0, 1.2, 0.0, 0.0, 0.0]), lo, hi)
    reqs, truth = [], []
    for i in range(80):
        t = i / 20.0
        if 1.2 <= t < 2.2:  # the hand unseen
            continue
        q = np.clip(home + 0.2 * np.sin(np.array([0.8, 0.5, 0.3, 0.9, 0.4, 0.6, 0.5]) * t), lo, hi)
        arms.yaw = yaw
        arms._lean(lean)
        ik.qpos[:] = arms.task.d.qpos
        ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
        mj.mj_kinematics(m, ik)
        frame = ik.site_xmat[arms.site[side]].reshape(3, 3).copy()
        reqs.append({"side": side, "t": t, "lean": lean, "yaw": yaw, "target_w": ik.site_xpos[arms.site[side]] * arms.scale,
                     "axes_w": frame, "human": {}, "open_0_1": 0.5, "source": "tracked"})
        truth.append(q)
    answers, info = g.solve(arms, reqs, device=dev.type)
    s = g.Side(arms, side, dev)
    arms.yaw = yaw
    arms._lean(lean)
    mj.mj_kinematics(m, arms.task.d)
    r0 = torch.as_tensor(np.repeat(arms.task.d.xmat[s.base].reshape(1, 3, 3), len(reqs), 0), dtype=torch.float32, device=dev)
    p0 = torch.as_tensor(np.repeat(arms.task.d.xpos[s.base][None], len(reqs), 0), dtype=torch.float32, device=dev)
    swivel = lambda q: g._swivel(s, r0, s.chain.fk(r0, p0, torch.as_tensor(np.asarray(q), dtype=torch.float32, device=dev))[2])[0].cpu().numpy()  # noqa: E731
    got = np.array([a["q"] for a in answers])
    off = np.degrees(np.abs((swivel(got) - swivel(truth) + math.pi) % (2 * math.pi) - math.pi))
    return {"reach": float(np.mean([a["reach_error_m"] <= wt.T2_REACH_OK_M for a in answers])),
            "max_step": float(np.abs(np.diff(got, axis=0)).max()), "swivel_off_deg_max": float(off.max()), "info": info}


def inside_body(arms, dev) -> dict:
    """A palm target held 3 cm inside the front of the trunk for 1 s (each side): the answers must stay clear of the
    body (MuJoCo body_penetration_m, SELF_OVERLAP_OK_M) and be marked target_inside_body."""
    mj, m, d = arms.mj, arms.task.m, arms.task.d
    arms.yaw = 0.0
    arms._lean(0.0)
    mj.mj_kinematics(m, d)
    trunk = mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, "trunk")
    box = next(x for x in range(m.ngeom) if m.geom_bodyid[x] == trunk and m.geom_type[x] == mj.mjtGeom.mjGEOM_BOX)
    rot, size = d.geom_xmat[box].reshape(3, 3), m.geom_size[box]
    front = int(np.argmax(np.abs(rot[0])))  # the box axis nearest the robot's forward (+X)
    inner = d.geom_xpos[box] + rot[:, front] * np.sign(rot[0, front]) * (size[front] - 0.03)
    axes = np.column_stack([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]])  # palm facing back, fingers up
    reqs = [{"side": side, "t": i / 20.0, "lean": 0.0, "yaw": 0.0, "target_w": (inner + [0, 0.02 * (1 if side == "left" else -1), 0]) * arms.scale,
             "axes_w": axes, "human": {}, "open_0_1": 0.5} for side in ("left", "right") for i in range(20)]
    answers, info = g.solve(arms, reqs, device=dev.type)
    return {"clear": float(np.mean([a["body_penetration_m"] <= wt.SELF_OVERLAP_OK_M for a in answers])),
            "flagged": float(np.mean([a["target_inside_body"] for a in answers])),
            "body_pen_max_m": max(a["body_penetration_m"] for a in answers), "info": info}


def mirror_check(arms, dev) -> dict:
    """MIRROR_SIGN: the right arm at MIRROR_SIGN x a left pose is that pose mirrored in the trunk's sagittal plane (its
    elbow, wrist and palm site, lean and turn 0), and the swivel _swivel reads is the same on both sides; the target
    relative to the shoulder (the learned prior's input) mirrors by its second axis."""
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    arms.yaw = 0.0
    arms._lean(0.0)
    mj.mj_kinematics(m, arms.task.d)
    rng, worst, swivel_off, rel_off = np.random.default_rng(3), 0.0, 0.0, 0.0
    t = lambda x: torch.as_tensor(np.asarray(x, float), dtype=torch.float32, device=dev)  # noqa: E731
    sides = {sd: g.Side(arms, sd, dev) for sd in ("left", "right")}
    lo, hi = sides["left"].chain.lo.cpu().numpy(), sides["left"].chain.hi.cpu().numpy()
    base = sides["left"].base
    r_trunk = arms.task.d.xmat[base].reshape(3, 3)
    flip = r_trunk @ np.diag([1.0, -1.0, 1.0]) @ r_trunk.T  # the trunk's sagittal mirror, in the world
    o = arms.task.d.xpos[base]
    for _ in range(50):
        q = lo + (hi - lo) * rng.random(7)
        got = {}
        for sd, qq in (("left", q), ("right", g.MIRROR_SIGN * q)):
            s = sides[sd]
            ik.qpos[:] = arms.task.d.qpos
            ik.qpos[arms.robot.qadr(arms.joint_names[sd])] = qq
            mj.mj_kinematics(m, ik)
            r0, p0 = t(ik.xmat[s.base].reshape(1, 3, 3)), t(ik.xpos[s.base][None])
            _, _, an, _ = s.chain.fk(r0, p0, t(qq[None]))
            site = ik.site_xpos[arms.site[sd]].copy()
            rel = (r0[0].cpu().numpy().T @ (site - an[0, 0].cpu().numpy()))
            got[sd] = (np.array([ik.xpos[mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, f"{sd}_elbow_pitch_link")], ik.xpos[mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, f"{sd}_wrist_roll_link")], site]),
                       float(g._swivel(s, r0, an)[0][0]), rel)
        mirrored = (got["left"][0] - o) @ flip.T + o
        worst = max(worst, float(np.abs(mirrored - got["right"][0]).max()))
        swivel_off = max(swivel_off, abs((got["left"][1] - got["right"][1] + math.pi) % (2 * math.pi) - math.pi))
        rel_off = max(rel_off, float(np.abs(got["left"][2] * [1.0, -1.0, 1.0] - got["right"][2]).max()))
    return {"pos_m": worst, "swivel_rad": swivel_off, "rel_m": rel_off}


def gap_branch(arms, dev) -> dict:
    """Two stretches of the right hand 5 s apart (past GAP_KEEP_S: no carry), the same arm pose on both. Both ends
    should keep one branch: the swivel within 30 deg of each other and of the truth."""
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    side = "right"
    lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[side]]].T
    home = np.clip(np.array([-0.7, 1.0, 0.0, 1.2, 0.0, 0.0, 0.0]), lo, hi)
    reqs, truth = [], []
    for i in range(40):
        t = i / 20.0 if i < 20 else 6.0 + (i - 20) / 20.0
        q = np.clip(home + 0.1 * np.sin(np.array([0.8, 0.5, 0.3, 0.9, 0.4, 0.6, 0.5]) * t), lo, hi)
        arms.yaw = 0.0
        arms._lean(0.2)
        ik.qpos[:] = arms.task.d.qpos
        ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
        mj.mj_kinematics(m, ik)
        reqs.append({"side": side, "t": t, "lean": 0.2, "yaw": 0.0, "target_w": ik.site_xpos[arms.site[side]] * arms.scale,
                     "axes_w": ik.site_xmat[arms.site[side]].reshape(3, 3).copy(), "human": {}, "source": "tracked"})
        truth.append(q)
    answers, info = g.solve(arms, reqs, device=dev.type)
    s = g.Side(arms, side, dev)
    mj.mj_kinematics(m, arms.task.d)
    r0 = torch.as_tensor(np.repeat(arms.task.d.xmat[s.base].reshape(1, 3, 3), len(reqs), 0), dtype=torch.float32, device=dev)
    p0 = torch.as_tensor(np.repeat(arms.task.d.xpos[s.base][None], len(reqs), 0), dtype=torch.float32, device=dev)
    sw = lambda q: g._swivel(s, r0, s.chain.fk(r0, p0, torch.as_tensor(np.asarray(q), dtype=torch.float32, device=dev))[2])[0].cpu().numpy()  # noqa: E731
    got, want = sw(np.array([a["q"] for a in answers])), sw(np.array(truth))
    wrap = lambda a: np.abs((a + math.pi) % (2 * math.pi) - math.pi)  # noqa: E731
    return {"ends_deg": float(np.degrees(wrap(got[19] - got[20]))), "truth_off_deg_max": float(np.degrees(wrap(got - want)).max()),
            "bridges": info["per_side"][side]["gap_bridges"]}


def off_picture(arms, dev, all_off: bool = False) -> dict:
    """A right hand on a smooth reachable path whose middle second is marked off_picture with its targets thrown 0.4 m
    out of reach: the off-picture answers stay near the path (their target is soft), the rest reach. all_off: every
    sample of the side off the picture (no on-picture choice to blend from), targets on the path."""
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    side = "right"
    lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[side]]].T
    home = np.clip(np.array([-0.7, 1.0, 0.0, 1.2, 0.0, 0.0, 0.0]), lo, hi)
    reqs, truth = [], []
    for i in range(60):
        t = i / 20.0
        q = np.clip(home + 0.15 * np.sin(np.array([0.8, 0.5, 0.3, 0.9, 0.4, 0.6, 0.5]) * t), lo, hi)
        arms.yaw = 0.0
        arms._lean(0.2)
        ik.qpos[:] = arms.task.d.qpos
        ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
        mj.mj_kinematics(m, ik)
        target = ik.site_xpos[arms.site[side]] * arms.scale
        off = all_off or 1.0 <= t < 2.0
        reqs.append({"side": side, "t": t, "lean": 0.2, "yaw": 0.0, "target_w": target + (np.array([0.3, -0.25, 0.1]) if off and not all_off else 0.0),
                     "axes_w": ik.site_xmat[arms.site[side]].reshape(3, 3).copy(), "human": {}, "source": "tracked",
                     **({"off_picture": True} if off else {})})
        truth.append(q)
    answers, info = g.solve(arms, reqs, device=dev.type)
    off = np.array([bool(r.get("off_picture")) for r in reqs])
    got = np.array([a["q"] for a in answers])
    return {"on_reach": float(np.mean([a["reach_error_m"] <= wt.T2_REACH_OK_M for a, o in zip(answers, off) if not o])) if (~off).any() else None,
            "finite": bool(np.isfinite(got).all()),
            "off_from_path_rad_max": float(np.abs(got[off] - np.array(truth)[off]).max()), "max_step": float(np.abs(np.diff(got, axis=0)).max()),
            "counted": info["per_side"][side]["off_picture_samples"]}


def wrist_barrier(arms, dev, w_wrist: float) -> dict:
    """A right hand close to the chest (elbow bent) reached by an arm whose wrist yaw (j5) and roll (j6) sit 2 % from a
    stop, solved with the wrist barrier at w_wrist: the share of answers with each wrist joint within 5 % of a stop, the
    reach share and the axis error p50 (the barrier must not cost the target)."""
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    side = "right"
    lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[side]]].T
    reqs = []
    for i in range(20):
        t = i / 20.0
        q = np.array([-0.5, 0.6, 0.0, 1.9, 0.0, 0.0, 0.0]) + 0.1 * np.sin(np.array([0.8, 0.5, 0.3, 0.9, 0.4, 0.6, 0.5]) * t)
        q[5], q[6] = hi[5] - 0.02 * (hi[5] - lo[5]), lo[6] + 0.02 * (hi[6] - lo[6])
        q = np.clip(q, lo, hi)
        arms.yaw = 0.0
        arms._lean(0.2)
        ik.qpos[:] = arms.task.d.qpos
        ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
        mj.mj_kinematics(m, ik)
        reqs.append({"side": side, "t": t, "lean": 0.2, "yaw": 0.0, "target_w": ik.site_xpos[arms.site[side]] * arms.scale,
                     "axes_w": ik.site_xmat[arms.site[side]].reshape(3, 3).copy(), "human": {}, "source": "tracked"})
    keep, g.W_LIMIT_WRIST = g.W_LIMIT_WRIST, w_wrist
    try:
        answers, _ = g.solve(arms, reqs, device=dev.type)
    finally:
        g.W_LIMIT_WRIST = keep
    q = np.array([a["q"] for a in answers])
    near = ((q - lo < 0.05 * (hi - lo)) | (hi - q < 0.05 * (hi - lo)))[:, g.WRIST_LIMIT_J]
    ax = [max(a["approach_error_deg"], a["closing_error_deg"]) for a in answers]
    return {"near_stop_j5_j6": near.mean(0).round(3).tolist(), "reach": float(np.mean([a["reach_error_m"] <= wt.T2_REACH_OK_M for a in answers])),
            "axes_p50_deg": round(float(np.median(ax)), 2)}


def trunk_check(arms, dev) -> dict:
    """t2_arm_gpu.trunk: a left hand held out at full stretch with the trunk turned TRUE_YAW and leaned TRUE_LEAN (the
    worker's lean), for 1 s of records, then 1 s of records with no hand; the follow's trunk upright at that lean. The
    trunk should turn toward the hand, then back to the follow's."""
    true_yaw, true_lean = 0.5, 0.2
    mj, m, ik = arms.mj, arms.task.m, arms.task.ik_data
    side = "left"
    jid = [mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[side]]
    lo, hi = m.jnt_range[jid].T
    arms.yaw = true_yaw
    arms._lean(true_lean)
    ik.qpos[:] = arms.task.d.qpos
    rng, best = np.random.default_rng(5), None
    for q in lo + (hi - lo) * rng.random((3000, len(jid))):  # the most stretched arm: hardest to reach from another trunk
        ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
        mj.mj_kinematics(m, ik)
        d = np.linalg.norm(ik.site_xpos[arms.site[side]] - ik.xanchor[jid[0]])
        if best is None or d > best[0]:
            best = (d, ik.site_xpos[arms.site[side]] * arms.scale, ik.site_xmat[arms.site[side]].reshape(3, 3).copy())
    times = np.arange(60) / 30.0
    reqs = [{"side": side, "t": float(t), "rec": i, "target_w": best[1], "axes_w": best[2]} for i, t in enumerate(times[:30])]
    arms.yaw = 0.0
    yaw, lean, info = g.trunk(arms, reqs, times, np.zeros(60), np.full(60, true_lean), device=dev.type)
    if yaw is None:
        return {"skipped": info["skipped"]}
    return {"held_yaw_deg": float(np.degrees(yaw[5:25].mean())), "held_lean_deg": float(np.degrees(lean[5:25].mean())),
            "free_yaw_deg": float(np.degrees(np.abs(yaw[50:]).max())), "free_lean_off_deg": float(np.degrees(np.abs(lean[50:] - true_lean).max())),
            "max_rate_deg_s": float(np.degrees(np.abs(np.diff(yaw)).max() * 30.0)), "info": info}


if __name__ == "__main__":
    want = sys.argv[1] if len(sys.argv) > 1 else "cpu"
    arms = wt.T2Arms(wt.ma.SHOULDER_H * 1.75)
    with g.device_slot(want, wait_s=10) as (dev, note):
        worst = fk_check(arms, dev)
        mirror = mirror_check(arms, dev)
    print(f"fk ({note}): worst body/site position error {worst * 1000:.3f} mm")
    assert worst < 1e-3, worst
    print("mirror (MIRROR_SIGN):", mirror)
    assert mirror["pos_m"] < 1e-4 and mirror["swivel_rad"] < 1e-3 and mirror["rel_m"] < 1e-4, mirror
    result = trunk_check(arms, torch.device(want))
    print("trunk toward a stretched hand:", {k: v for k, v in result.items() if k != "info"})
    if "skipped" not in result:  # GPU only (without it the follow stays)
        assert result["held_yaw_deg"] > 15 and abs(result["held_lean_deg"] - 11.5) < 10, result
        assert result["free_yaw_deg"] < 10 and result["free_lean_off_deg"] < 7, result
    result = gap_branch(arms, torch.device(want))
    print("one branch across a 5 s gap:", result)
    assert result["bridges"] == 1 and result["ends_deg"] < 30 and result["truth_off_deg_max"] < 30, result
    result = off_picture(arms, torch.device(want))
    print("off the picture (soft target):", result)
    assert result["counted"] == 20 and result["on_reach"] >= 0.95 and result["max_step"] < wt.ARM_BRANCH_RAD and result["off_from_path_rad_max"] < 0.6, result
    result = off_picture(arms, torch.device(want), all_off=True)
    print("a side all off the picture:", result)
    assert result["counted"] == 60 and result["finite"] and result["max_step"] < wt.ARM_BRANCH_RAD, result
    free, barred = wrist_barrier(arms, torch.device(want), 0.0), wrist_barrier(arms, torch.device(want), g.W_LIMIT_WRIST)
    print("wrist near its stops, no barrier / W_LIMIT_WRIST:", free, barred)
    assert sum(barred["near_stop_j5_j6"]) <= sum(free["near_stop_j5_j6"]) - 0.5, (free, barred)
    assert barred["reach"] >= 0.95 and barred["axes_p50_deg"] < 2.0, barred
    for tool, solver in (("hand", arms), ("gripper", wt.T2Arms(wt.ma.SHOULDER_H * 1.75, tool="gripper"))):
        result = synthetic(solver, torch.device(want))
        print(f"synthetic {tool}:", {k: v for k, v in result.items() if k != "info"}, result["info"]["seconds"], result["info"]["device"])
        assert result["reach"] >= 0.95 and result["axes"] >= 0.9 and result["max_step"] < 1.0, result
        assert result["inside_flagged"] == 0, result  # reachable clear of the body: never marked
        if tool == "hand":
            assert result["finger_tip_worse_than_cpu_m"] <= 0.001 and result["finger_tip_max_m"] <= wt.FINGER_OK_M, result
        if tool == "hand":
            result = branch_hold(solver, torch.device(want))
            print("one branch through a 1 s gap:", {k: v for k, v in result.items() if k != "info"}, result["info"]["per_side"]["right"]["posture_prior"].get("used"))
            assert result["reach"] >= 0.95 and result["max_step"] < wt.ARM_BRANCH_RAD and result["swivel_off_deg_max"] < 30, result
        result = inside_body(solver, torch.device(want))
        print(f"{tool}, target inside the trunk:", {k: v for k, v in result.items() if k != "info"}, result["info"]["per_side"])
        assert result["clear"] == 1.0 and result["flagged"] >= 0.9, result
    print("ok")
