"""A trained twin policy played over its twins' whole timelines, for the dashboard's worker twin viewer (display only).

    /mnt/models/venv/bin/python spatial/service/twin_play.py <twin_train run folder> [--twins <worker_twin.json> ...]
        [--controller rl|bc] [--workers 4]

Writes <run folder>/play/<twin job id>.json (augur.twin-play.v1) per twin the run trained on, and adds
status.json "play" {<twin job id>: "play/<twin job id>.json"} so the viewer offers it.

What it is: the run's policy (rl: BC + the RL residual; bc: BC alone; default the best one it has) acting closed loop in
twin_train's MuJoCo sim over each twin's whole run in episodes of 375 steps = 15 s, nominal physics, no objects. Each
episode starts from the twin's own pose 2 s before its turn and is faded in over the last 1 s of that overlap (a linear
blend of joint angles with the episode before), so the shown motion does not jump where episodes hand over; the blend
is display only. Its joints are taken at each twin sample's nearest 25 Hz step and posed
on the twin's own T2 (twin_playback's forward kinematics, the twin's display trunk lean and yaw), so the viewer draws them
exactly as it draws the twin's own answers. The sim's trunk is fixed upright; the arm joints are the same either way.

--twins: the twin files in the run's order, where they now live (default: the paths the run recorded). Each must be the
same bytes the run trained on (twin_train's twin_sha), else nothing is played; a checkpoint from before twin_sha cannot
check that, so --twins is then taken on trust (said in each file's twin_check). The segments, held-out steps and scored
set are checked against the run's split key (segments_sha, val_steps_sha, scored_sha); the policy smoothing is the run's.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "local")]
import twin_train as tt  # noqa: E402

RES0 = dict(tt.RES)  # this code's residual scale: a run that recorded none plays with it
SCHEMA, PIECE, OVER = "augur.twin-play.v1", 375, 50  # 15 s episodes, each started 2 s early and faded in over its last 1 s


def _sha(path) -> str | None:
    """twin_train.split_key's digest of one segments file (None: no file)."""
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16] if path and Path(path).is_file() else None


def play(run: Path, twins=None, controller=None, workers=4, segments=None, log=print) -> dict:
    import hashlib

    import torch

    torch_, BC, ActorCritic = tt._nets()
    has_rl = (run / "rl.pt").is_file()
    controller = controller or ("rl" if has_rl else "bc")
    ck = torch.load(run / ("rl.pt" if controller == "rl" else "bc.pt"), map_location="cpu", weights_only=False)
    bck = torch.load(run / "bc.pt", map_location="cpu", weights_only=False)
    key = bck.get("split") or {}
    prov = ck.get("provenance") or {}
    recorded = prov.get("twin")
    paths = [Path(x) for x in (twins or (recorded if isinstance(recorded, list) else [recorded]))]
    segs = prov.get("segments")
    segs = segs if isinstance(segs, list) else [segs]
    want_seg = key.get("segments_sha")
    want_seg = want_seg if isinstance(want_seg, list) else [want_seg] * len(paths)
    reference = ((prov.get("reference") or {}).get("variant")) or "raw"
    if ck.get("net"):
        tt.NET.update(ck["net"])
    # the run's own residual scale (rl.pt records it; widened 2026-11-30), so a run from before plays as trained
    tt.RES = dict(ck.get("residual_rad") or RES0)
    # the run's own arm step cap in its shaped reference (a run from before it had none), so it plays as trained
    gs = prov.get("grasp_shaping") or next((r["provenance"]["grasp_shaping"] for r in prov.get("runs") or []
                                            if (r.get("provenance") or {}).get("grasp_shaping")), None) or {}
    tt.ARM_SLEW_RAD = float(gs.get("arm_slew_rad") or 0.0)
    tt.MIN_CARRY_M = float(gs.get("min_carry_m") or 0.0)  # and its release rule
    # 2026-12-03: its finger rounding and arm smoothing (keyed; a run from before them had neither)
    tt.FINGER_SMOOTH_S = float(gs.get("finger_smooth_s") or 0.0)
    tt.FINGER_LETGO = bool(gs.get("finger_letgo") or False)
    tt.SHAPED_SMOOTH_S = float(gs.get("shaped_smooth_s") or 0.0)
    tt.SHAPED_LOCK = bool(gs.get("shaped_lock", True))
    if gs.get("arm_slew_catchup") is not None:
        tt.ARM_SLEW_CATCHUP = int(gs["arm_slew_catchup"])
    # the run's own palm-turn repair in its reference (a run from before it had none), so it plays as trained
    pt = prov.get("palm_turns") or next((r["provenance"]["palm_turns"] for r in prov.get("runs") or []
                                         if (r.get("provenance") or {}).get("palm_turns")), None) or {}
    tt.PALM_TURN_MAX_DEG_S = float(pt.get("max_deg_s") or 0.0)
    for k_, name in (("step_rad", "PALM_TURN_STEP_RAD"), ("jump_rad", "PALM_TURN_JUMP_RAD"), ("hold_deg", "PALM_TURN_HOLD_DEG"),
                     ("pad_s", "PALM_TURN_PAD_S"), ("max_win_s", "PALM_TURN_MAX_WIN_S"), ("pull", "PALM_TURN_PULL"),
                     ("rejoin_s", "PALM_TURN_REJOIN_S"), ("rejoin_rad_s", "PALM_TURN_REJOIN_RAD_S"),
                     ("meet_rad", "PALM_TURN_MEET_RAD"), ("miss_m", "PALM_TURN_MISS_M"),
                     ("path_ratio", "PALM_TURN_PATH_RATIO")):
        if pt.get(k_) is not None:
            setattr(tt, name, float(pt[k_]))
    if key.get("palm_turns") != tt.palm_turn_key():  # another round of the repair, or other constants: another reference
        raise SystemExit(f"twin_play: the run's palm-turn repair {key.get('palm_turns')} is not this code's "
                         f"{tt.palm_turn_key()}: play it with the code it trained on")
    refs = [tt.load_twin(p, reference) for p in paths]
    sim = tt.build_sim()
    for n, (r, p) in enumerate(zip(refs, paths)):
        # the segments the run trained with, by content: --segments, the recorded path, beside the twin; none if it had none
        found = [x for x in [(segments or [None] * len(paths))[n], segs[n] if n < len(segs) else None, p.parent / "task_segments.json"]
                 if x and Path(x).is_file()]
        if want_seg[n] is None:
            sp = None
        else:
            sp = next((Path(x) for x in found if _sha(x) == want_seg[n]), None)
            if sp is None:
                raise SystemExit(f"twin_play: no segments file for {p.parent.name} with the run's content ({want_seg[n]}); "
                                 f"tried {[str(x) for x in found]}: pass --segments")
        tt.prepare(r, sim, json.loads(sp.read_text()) if sp else None)
    ref = tt.join(refs) if len(refs) > 1 else refs[0]
    if not hasattr(ref, "run_start"):
        ref.run_start = np.array([0])
    # the held-out steps and the scored set must be the run's own, else held_out_s would label the wrong stretches
    got = {"val_steps_sha": hashlib.sha256(np.flatnonzero(ref.val).astype(np.int64).tobytes()).hexdigest()[:16],
           "scored_sha": hashlib.sha256(np.ascontiguousarray(ref.scored).tobytes()).hexdigest()[:16]}
    if key.get("val_steps_sha") is not None and key["val_steps_sha"] != got["val_steps_sha"]:
        raise SystemExit(f"twin_play: val_steps_sha differs from the run's ({run / 'bc.pt'}): not the split it trained on")
    unknown = [k for k in ("segments_sha", "val_steps_sha", "scored_sha") if k not in key]
    split_check = (f"not checked ({', '.join(unknown)} missing from the run's split key: an older checkpoint); held_out_s "
                   "may differ from training's") if unknown else "checked: segments and held-out steps are the run's"
    if key.get("scored_sha") is not None and key["scored_sha"] != got["scored_sha"]:
        # the scored set says which steps a metric counts (the self-contact mask, a closed-loop MuJoCo replay whose
        # contacts can differ on another machine) and where the controller's gap band holds the forearm and wrist
        split_check += ("; the scored set differs from training's (self-contact mask replayed on another machine): the "
                        "gap band follows this machine's")
    if ref.instances:  # as training: each object's place in the hand and its grip, fitted on the run's own objects
        rec = key.get("objects")  # recorded paths (None: the run had stand-ins); moved since: the folder beside each twin
        rec = (rec if isinstance(rec, list) else [rec]) if rec is not None else [None] * len(paths)
        dirs = [r if r and Path(r).is_dir() else (b if r else None) for r, b in zip(rec, tt.objects_dirs(None, paths))]
        # the run's own object placement (a run from before it placed every object with a yaw only)
        orest = prov.get("object_rest") or {}
        tt.OBJECT_REST = bool(orest.get("on"))
        if orest.get("tip_max_deg") is not None:  # and its own rule for meshes that fell over in their settle test
            tt.REST_TIP_MAX_DEG = float(orest["tip_max_deg"])
        if orest.get("standing_priors") is not None:
            tt.STANDING_PRIORS = tuple(orest["standing_priors"])
        sim = tt.build_sim(dirs, ref.instances)
        rec_rest = (prov.get("object_rest") or {}).get("rest_quat") or {}
        moved = [k for k, q in rec_rest.items()
                 if not any(s["name"] == k and np.allclose(q, s["rest"], atol=1e-4) for s in sim.slots)]
        if moved:  # the objects folder was rebuilt since: other rest poses than the run trained on
            split_check += f"; objects at other rest poses than training's ({', '.join(moved)})"
        # the run's own hold squeeze (a run from before it had none), so its grasps play as trained
        tt.GRASP_HOLD_RAD = float((prov.get("grasp_fit") or {}).get("grasp_hold_rad") or 0.0)
        tt.FIT_PREFER_TURN = bool((prov.get("grasp_fit") or {}).get("prefer_turn"))  # and its choice of hold
        tt.fit_holds(ref, sim)
    # act as the controller was trained and measured: its own checkpoint's smoothing (an RL trained with --stage rl on an
    # older bc.pt has another controller than that bc.pt), else bc.pt's (a --no-smooth run: no smoothing)
    sm = ck.get("smoothing") or bck.get("smoothing") or {}
    if sm:
        ref.ensemble_k = sm.get("ensemble_k")
        ref.slew = None if sm.get("slew_rad_per_step") is None else np.array(sm["slew_rad_per_step"], float)
    # the run's own low-pass, finger backlash and gap band: a run from before them had none
    ref.alpha, ref.backlash, ref.band_on = sm.get("target_alpha"), sm.get("finger_backlash_rad"), bool(sm.get("gap_band"))
    ref.filter_around = sm.get("filter_around")  # a run from before 2026-11-28 filtered the targets themselves
    keys = ("pre_steps", "release_steps", "edge_steps")
    if ref.backlash is not None and [(sm.get("finger_backlash_where") or {}).get(k) for k in keys] != [tt.backlash_where()[k] for k in keys]:
        # a backlash trained on other windows (before grasp_backlash: on every step) would not play as trained
        raise ValueError(f"{run.name}: its finger backlash windows ({sm.get('finger_backlash_where')}) are not this code's "
                         f"({ {k: tt.backlash_where()[k] for k in keys} }); play it with the code it was trained with")
    checked = "twin bytes match the run's (twin_sha)"
    if (tt.ck_split(run / "bc.pt") or {}).get("twin_sha") is None and twins:
        # ponytail: a checkpoint from before twin_sha only knows the paths it trained on; --twins is taken on trust
        checked = "not checked: the checkpoint predates twin_sha; --twins taken on trust"
        ref.path, saved_paths = Path(recorded if isinstance(recorded, str) else recorded[0]), getattr(ref, "paths", None)
        if saved_paths is not None:
            ref.paths = [Path(x) for x in recorded]
        try:
            bc = tt.load_bc(run / "bc.pt", ref, "cpu")
        finally:
            ref.path = paths[0]
            if saved_paths is not None:
                ref.paths = saved_paths
    else:
        bc = tt.load_bc(run / "bc.pt", ref, "cpu")  # refuses other twin bytes (twin_sha) or another network shape
    ac = None
    if controller == "rl":
        ac = ActorCritic()
        ac.load_state_dict(ck["state_dict"])
        ac.eval()
    act = tt.controllers(ref, bc, ac, torch, "cpu")[controller]
    bounds = [(int(ref.run_start[n]), int(ref.run_start[n + 1]) if n + 1 < len(paths) else ref.K) for n in range(len(paths))]
    # Episodes of PIECE steps over each whole run, each started OVER steps early from the twin's own pose and faded in
    # over the second half of that overlap, so the shown motion has no jump where one episode hands over to the next.
    pieces = [((max(lo, s - OVER), min(s + PIECE, hi - 1) - max(lo, s - OVER), []), s) for lo, hi in bounds for s in range(lo, hi - 1, PIECE)]
    log(f"{controller}: {len(pieces)} episodes over {len(paths)} twin(s), reference {reference}")
    vec = tt.VecEnv(sim, ref, workers, 0)
    try:
        runs = tt.run_episodes(vec, [p for p, _ in pieces], act)
    finally:
        vec.close()
    Q = np.full((ref.K, tt.NJ), np.nan)
    for ((a, _, _), s), x in zip(pieces, runs):
        traj = np.vstack([ref.q[a], x[:, -tt.NJ:]])  # the episode's start is the twin's own pose
        idx = np.arange(a, a + len(traj))
        w = np.clip((idx - (s - OVER // 2)) / max(OVER // 2, 1), 0.0, 1.0)[:, None] if s > a else np.ones((len(idx), 1))
        prev = Q[idx]
        Q[idx] = np.where(np.isnan(prev), traj, (1 - w) * prev + w * traj)
    out = {}
    for p, (lo, hi) in zip(paths, bounds):
        out[p.parent.name] = dict(path=p, q=Q[lo:hi], starts=[(s - lo) * tt.DT for _, s in pieces if lo <= s < hi],
                                  val=[[round((a - lo) * tt.DT, 2), round((b - lo) * tt.DT, 2)] for a, b, v in ref.stretches if v and lo <= a < hi])
    return dict(controller=controller, reference=reference, runs=out, twin_check=checked, split_check=split_check)


def pose(twin: dict, q: np.ndarray, log=print) -> dict:
    """q (25 Hz grid, NJ) posed per twin sample on the twin's own T2 (twin_playback.Robot.bodies_fast)."""
    import twin_playback as tp
    import worker_twin as wt

    samples = twin["samples"]
    t = np.array([s["t"] for s in samples], float)
    k = np.clip(np.rint(t / tt.DT).astype(int), 0, len(q) - 1)
    pb = twin.get("playback") or {}
    head = pb.get("t2_head") or {}
    lean = np.radians(head["lean_deg"]) if len(head.get("lean_deg") or []) == len(t) else \
        np.radians([(s.get("t2_head") or {}).get("lean_deg") or 0.0 for s in samples])
    yaw = np.radians(head["yaw_deg"]) if len(head.get("yaw_deg") or []) == len(t) else \
        np.radians([(s.get("t2_head") or {}).get("yaw_deg") or 0.0 for s in samples])
    arms = wt.T2Arms(twin["body"]["neck_height_m"])
    if abs(arms.scale - twin["robot"]["scale"]) > 1e-3:
        raise SystemExit(f"twin_play: this T2 scales by {arms.scale:.4f}, the twin's by {twin['robot']['scale']}")
    robot = tp.Robot(arms)
    sides = {}
    for j, side in enumerate(tt.SIDES):
        cols = q[k, tt.NS * j:tt.NS * j + tt.NS]
        ok = np.isfinite(cols).all(axis=1)
        bodies = [np.round(robot.bodies_fast(side, lean[i], yaw[i], cols[i, :7], cols[i, 7:]), 4).tolist() if ok[i] else None
                  for i in range(len(t))]
        for i in range(len(t)):  # a sample without a played step holds the nearest one that has it
            if bodies[i] is None:
                near = np.flatnonzero(ok)
                if len(near):
                    bodies[i] = bodies[int(near[np.argmin(np.abs(near - i))])]
        sides[side] = {"bodies": bodies, "q": np.round(np.nan_to_num(cols, nan=0.0), 4).tolist(),
                       "held_samples": int((~ok).sum())}  # no played step (an episode that went unstable): nearest pose held
        log(f"  {side}: {int(ok.sum())} of {len(t)} samples played")
    return sides


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run", help="a twin_train run folder (bc.pt, rl.pt)")
    p.add_argument("--twins", nargs="+", help="the run's twin files where they now live, in the run's order")
    p.add_argument("--controller", choices=("rl", "bc"))
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--segments", nargs="+", help="each twin's task segments file, in the run's order (checked against the "
                                                 "run's segments_sha; default: the recorded path, else beside the twin)")
    p.add_argument("--also", nargs="+", default=[], metavar="TRAINED=OTHER",
                   help="also pose a trained twin's play on another twin file of the same capture with the same sample times "
                        "(a newer build): <trained twin job id>=<other worker_twin.json>")
    args = p.parse_args(argv)
    run, started = Path(args.run), time.time()
    res = play(run, args.twins, args.controller, args.workers, args.segments)
    (run / "play").mkdir(exist_ok=True)
    made, jobs = {}, list(res["runs"].items())
    for spec in args.also:
        trained, other = spec.split("=", 1)
        if trained not in res["runs"]:
            raise SystemExit(f"twin_play: --also {spec}: {trained} is not a twin this run trained on ({', '.join(res['runs'])})")
        jobs.append((Path(other).parent.name, dict(res["runs"][trained], path=Path(other), posed_from=trained)))
    for twin_id, r in jobs:
        twin = json.loads(r["path"].read_text())
        if r.get("posed_from"):  # the same capture and sample times, or the played steps would land at other moments
            base = json.loads(res["runs"][r["posed_from"]]["path"].read_text())
            ta, tb = [s["t"] for s in base["samples"]], [s["t"] for s in twin["samples"]]
            if (base.get("source") or {}).get("capture_id") != (twin.get("source") or {}).get("capture_id") or len(ta) != len(tb) \
                    or max(abs(a - b) for a, b in zip(ta, tb)) > 1e-3:
                raise SystemExit(f"twin_play: {twin_id} is not {r['posed_from']}'s capture with its sample times")
        print(f"{twin_id}: posing {len(twin['samples'])} samples")
        doc = {"schema": SCHEMA, "display_only": True, "controller": res["controller"], "reference": res["reference"],
               "run": run.name, "twin_id": twin_id, "twin_check": res["twin_check"], "split_check": res["split_check"], "trained_on": r.get("posed_from") or twin_id, "t": [s["t"] for s in twin["samples"]], "t2": pose(twin, r["q"]),
               "episode_starts_s": [round(x, 2) for x in r["starts"]], "held_out_s": r["val"],
               "note": "The policy acting closed loop in twin_train's MuJoCo sim (nominal physics, no objects), in 15 s "
                       "episodes each started 2 s early from the twin's own pose and cross-faded in (display only); "
                       "held_out_s: stretches it never trained on (split_check says whether that is the run's own split)."}
        (run / "play" / f"{twin_id}.json").write_text(json.dumps(doc, separators=(",", ":")), newline="\n")
        made[twin_id] = f"play/{twin_id}.json"
    status_path = run / "status.json"
    if status_path.is_file():
        st = json.loads(status_path.read_text())
        st["play"] = {**(st.get("play") or {}), **made}
        st["play_controller"] = res["controller"]
        tmp = status_path.with_name(".status.json.tmp")  # the server reads it on every jobs poll: never half-written
        tmp.write_text(json.dumps(st), newline="\n")
        os.replace(tmp, status_path)
    print(json.dumps({"ok": True, "play": made, "seconds": round(time.time() - started, 1)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
