"""Robot's-eye video for robot_sim episodes: the job's Gaussian splat seen from a camera on the robot's
head at each sampled frame of a rollout, rendered on the GPU and written as an H.264 MP4.

Frames. rollout.json (robot_sim.simulate) gives every body's pose in the Augur world (metres, +Y up, the
job's own scene frame) as [x, y, z, qx, qy, qz, qw]; the quaternion turns the body's own MJCF axes into
the world (x forward, y left, z up for every mount body below). A head camera is (body, offset in that
body's frame, pitch below the body's +X). camera_matrices() turns it into OpenCV world-to-camera matrices
(x right, y down, z forward): what gaussian_refiner.render_views and compact.render_cpu draw with and what
reconstruction.json "extrinsic" stores. K is published like capture_import's, pixel centres at integers;
the renderers get K + 0.5 px, as in clean_check.scaled_k.

The video is synthetic: novel views of a real capture along a simulated walk. The robot's own body is not
drawn, and space the capture never saw renders black ("coverage": the share of each frame the splat covers).

GPU: render() first takes the GPU slot every fit takes (the exclusive flock of worker.gpu_slot, on
AUGUR_GPU_LOCK, else LOCAL_STORAGE_ROOT/.gpu.lock as local/server.py sets it), waiting as long as a fit
holds it. A child process then draws, and the lock goes as soon as that process has exited (its CUDA
context with it). device="cpu" draws with compact.render_cpu in this process instead, without the lock:
slow, for checks and tests.

  /mnt/models/venv/bin/python robot_camera.py <job_dir> <rollout.json> <out.mp4> [--fps 10] [--size 224x224] [--cpu]
writes the MP4 and <out>.json, the metadata head_video() returns (K, mount, splat, per-frame world-to-camera
matrices and rollout frame indices, coverage, GPU wait and render time).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

# gsplat JIT-builds one shared kernel cache (/mnt/torch_extensions) on its first CUDA call: with other archs
# than worker.py's the build hash changes and all of it is rebuilt (~11 min; on 2026-11-11 a rebuild swapped
# the VM and stalled a fit). Set before torch or gsplat is imported; the drawing child inherits both.
os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "8.0;8.6;12.0")
os.environ.setdefault("MAX_JOBS", "2")  # gsplat's own default is 10 parallel compiles if a rebuild happens anyway
# The same Ninja as the fits (worker.py puts the venv's bin first): the venv's 1.13 writes a v7 .ninja_log that
# /usr/bin/ninja 1.10 cannot read, and a render that built with 1.10 rebuilt the whole shared gsplat extension
# (2026-11-11), which the next fit would then have rebuilt again with 1.13.
os.environ["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / "local")]  # lerobot_export

SIZE = (224, 224)  # width, height
HFOV_DEG = 90.0
# Head cameras: robot -> (body, offset in that body's MJCF frame in metres (x forward, y left, z up), pitch in
# degrees below the body's +X). Measured on robot_sim's models (2026-11-11): walking at 0.5 m/s on a flat
# floor, every mount body's +X stays level within 2 deg on average, so the camera looks about 25 deg down.
MOUNTS = {
    "g1": ("pelvis", (0.0537, 0.0175, 0.4739), 25.0),  # Unitree's D435: g1_12dof.urdf fixed waist + d435_joint (tilted 47.6 deg there)
    "h1": ("pelvis", (0.11, 0.0, 0.69), 25.0),  # no camera in the model: 1.5 cm behind the face where it sticks out most
    "h1_2": ("torso_link", (0.11, 0.0, 0.69), 25.0),  # the same head as H1
    "t2": ("head_pitch_link", (0.095, 0.0, 0.095), 25.0),  # no camera in the model: 1.2 cm behind the brow at the top of the face
    "k1": ("aahead_pitch_link", (0.0536, -0.0115, 0.1023), 25.0),  # Booster's head_realsense_rgb_link (15 deg down in the model)
    "t1": ("aahead_pitch_link", (0.064, -0.0115, 0.1084), 25.0),  # Booster's head_realsense_rgb_link (8 deg down in the model)
    # Measured by the fit-side session on the models, 2026-11-12: the front of each head (no camera in these models).
    "tienkung": ("Base_link", (0.107, 0.0, 0.683), 25.0),  # no head body: 6 cm below the head top, 1.68 m up
    "galbot_s1": ("head_link1", (0.095, 0.0, 0.064), 25.0),  # mid-height of the head, 1.21 m with the torso lifted 0.3
    "galbot_one": ("head_link1", (0.084, 0.0, 0.036), 25.0),  # 1.47 m; the Galbot head joints are servo-held at 0
}
# The camera's axes (columns: x right, y down, z forward) in a body frame with x forward, y left, z up.
OPTICAL = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])


def intrinsics(size=SIZE, hfov_deg: float = HFOV_DEG) -> np.ndarray:
    """K of a (width, height) pinhole camera with square pixels, pixel centres at integers."""
    width, height = size
    f = width / 2 / math.tan(math.radians(hfov_deg) / 2)
    return np.array([[f, 0.0, (width - 1) / 2], [0.0, f, (height - 1) / 2], [0.0, 0.0, 1.0]])


def camera_matrices(rollout: dict, mount) -> np.ndarray:
    """(N, 4, 4) OpenCV world-to-camera matrices of mount = (body, offset, pitch) at every rollout frame."""
    from scipy.spatial.transform import Rotation

    body, offset, pitch = mount
    if body not in rollout["bodies"]:
        raise ValueError(f"the rollout has no body {body!r} to carry the {rollout.get('robot')} head camera")
    frames = np.asarray(rollout["frames"], float)
    pose = frames.reshape(len(frames), len(rollout["bodies"]), 7)[:, rollout["bodies"].index(body)]
    to_world = Rotation.from_quat(pose[:, 3:]).as_matrix()  # body axes in the world; scipy reads [x, y, z, w] like the rollout
    a = math.radians(pitch)
    tilt = np.array([[math.cos(a), 0.0, math.sin(a)], [0.0, 1.0, 0.0], [-math.sin(a), 0.0, math.cos(a)]])  # about +Y: +X goes down
    axes = to_world @ (tilt @ OPTICAL)  # camera axes in the world
    centre = pose[:, :3] + to_world @ np.asarray(offset, float)
    w2c = np.tile(np.eye(4), (len(pose), 1, 1))
    w2c[:, :3, :3] = axes.transpose(0, 2, 1)
    w2c[:, :3, 3] = -np.einsum("nji,nj->ni", axes, centre)
    return w2c


def pick_frames(count: int, rollout_fps: float, fps: float) -> np.ndarray:
    """Indices of the rollout frames nearest t = 0, 1/fps, 2/fps, ... up to its last frame."""
    if not 0 < fps <= rollout_fps:
        raise ValueError(f"fps must be in (0, {rollout_fps}], the rollout's own rate")
    step = rollout_fps / fps
    return np.floor(np.arange(int((count - 1) / step + 1e-9) + 1) * step + 0.5).astype(int)


@contextlib.contextmanager
def gpu_slot():
    """Hold the GPU slot every fit takes (worker.gpu_slot's exclusive flock), waiting while another job holds
    it; yields the seconds waited and lets it go on exit."""
    import fcntl

    path = os.environ.get("AUGUR_GPU_LOCK") or Path(os.environ.get("LOCAL_STORAGE_ROOT") or Path.home() / "xl-local-storage") / ".gpu.lock"
    started = time.monotonic()
    with open(path, "a") as handle:  # closing it releases the lock
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print(f"robot_camera: waiting for the GPU ({path} is held by another job)", file=sys.stderr, flush=True)
                fcntl.flock(handle, fcntl.LOCK_EX)
            # Object, panorama, worldgen and video jobs own the card without this lock (server.py: no gpu_lock), and
            # the server starts the next queued one without seeing a render: wait until none is running or queued.
            busy = exclusive_jobs()
            if not busy:
                break
            fcntl.flock(handle, fcntl.LOCK_UN)  # fits may use the card meanwhile; ask again later
            print(f"robot_camera: waiting for the GPU ({busy} has it without the lock)", file=sys.stderr, flush=True)
            time.sleep(60)
        if time.monotonic() - started > 1:
            print(f"robot_camera: got the GPU after {time.monotonic() - started:.0f} s", file=sys.stderr, flush=True)
        yield time.monotonic() - started


EXCLUSIVE_KINDS = ("object", "panorama", "worldgen", "framecrafter", "viewcrafter")  # server.py KINDS without gpu_lock


def exclusive_jobs() -> str:
    """The running or queued server jobs that use the GPU without the GPU lock ("" when none, or no server)."""
    import urllib.request

    request = urllib.request.Request(os.environ.get("AUGUR_URL", "http://127.0.0.1:8787") + "/jobs",
                                     headers={"Authorization": f"Bearer {os.environ['AUGUR_API_KEY']}"} if os.environ.get("AUGUR_API_KEY") else {})
    try:
        jobs = json.load(urllib.request.urlopen(request, timeout=30))["jobs"]
    except Exception as error:  # a server too busy to answer is not a free GPU (a render once started next to TRELLIS)
        if os.environ.get("AUGUR_RENDER_WITHOUT_SERVER"):  # a CLI run with no server to ask: the lock alone
            return ""
        return f"the server did not answer ({type(error).__name__})"
    return ", ".join(f"{j['kind']} {j['job_id'][:8]} ({j['state']})" for j in jobs
                     if j.get("kind") in EXCLUSIVE_KINDS and j.get("state") in ("running", "queued"))


def _draw(splat: str, w2c, ks, size, antialiased: bool, device: str):
    """render()'s drawing, K already at the renderers' +0.5: (uint8 frames, mean alpha per frame, float16 depth
    per frame: the splat's expected z-depth where it is opaque, inf elsewhere and on the CPU path)."""
    width, height = size
    if device == "cpu":
        import torch

        import clean_check
        import compact

        g = clean_check.gaussians(Path(splat))

        def views():  # clean_check.render, keeping the alpha
            for view, k in zip(w2c, ks):
                centre = torch.from_numpy((-view[:3, :3].T @ view[:3, 3]).astype(np.float32))
                colors = compact.sh_colors(g["dc"], g["rest"], g["means"], centre)
                rgb, alpha = compact.render_cpu(g["means"], g["quats"], g["scales"], g["opacity"], colors,
                                                torch.from_numpy(np.asarray(view, np.float32)), torch.from_numpy(k.astype(np.float32)),
                                                width, height, antialiased=antialiased)
                yield rgb.clamp(0, 1).numpy(), alpha.numpy(), None

        drawn = views()
    else:
        from gaussian_refiner import render_views

        drawn = ((rgb, alpha, depth) for rgb, depth, alpha, _ in render_views(Path(splat), w2c, ks, (height, width), max(width, height), antialiased))
    frames, coverage, depths = [], [], []
    for rgb, alpha, depth in drawn:
        frames.append((rgb * 255 + 0.5).astype(np.uint8))
        coverage.append(round(float(alpha.mean()), 4))
        depths.append(np.full(alpha.shape, np.inf, np.float16) if depth is None else np.where(alpha > 0.5, depth, np.inf).astype(np.float16))
    return np.stack(frames), coverage, np.stack(depths)


def render(splat: Path, w2c, k, size=SIZE, antialiased: bool = False, device: str = "cuda") -> dict:
    """The splat through each world-to-camera matrix with K ((3, 3), or one per view; pixel centres at
    integers) at size (width, height): {"frames": (N, height, width, 3) uint8, "coverage": mean alpha per
    frame, "gpu_wait_s", "render_s"}. render_s on the GPU is how long the lock was held."""
    ks = np.array(np.broadcast_to(k, (len(w2c), 3, 3)), np.float64)
    ks[:, :2, 2] += 0.5  # the renderers put pixel centres at +0.5
    args = (str(splat), np.asarray(w2c, np.float64), ks, tuple(size), antialiased, device)
    if device == "cpu":
        waited, started = 0.0, time.monotonic()
        frames, coverage, depths = _draw(*args)
    else:
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor

        if os.environ.get("CUDA_VISIBLE_DEVICES") == "":  # robot_sim's CPU-only setting: fail now, not after hours in the queue
            raise RuntimeError("the GPU is hidden here (CUDA_VISIBLE_DEVICES is empty); run with it visible, or device='cpu'")
        with gpu_slot() as waited:
            started = time.monotonic()
            # A child process draws, so its CUDA context is gone before the lock is let go (fits run with ~1 GB of
            # an 8 GB card free) and the caller never has one. A child that dies raises here; the lock still goes.
            # ponytail: the child's imports (4 s warm, 18 s cold under load) count inside the lock; start the
            # child and import before taking the lock if that ever matters next to fits that hold it for hours.
            with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
                frames, coverage, depths = pool.submit(_draw, *args).result()
    return {"frames": frames, "coverage": coverage, "depth": depths, "gpu_wait_s": waited, "render_s": time.monotonic() - started}


# ---- simulated things drawn over the splat --------------------------------------------------------------
def gripper_parts() -> dict:
    """robot_sim.add_grippers' boxes, (body-frame centre, half sizes) per body suffix: its GRIP_PALM and GRIP_FINGER, or
    the 8 cm gripper's (11 cm palm) for a robot_sim from before they existed. ponytail: a rollout drawn after the
    gripper changed gets the current boxes; record them in the rollout if old episodes are re-rendered."""
    try:
        import robot_sim as rs
    except ImportError:
        rs = None
    palm = getattr(rs, "GRIP_PALM", ([0, 0, 0.015], [0.02, 0.055, 0.015]))
    finger = getattr(rs, "GRIP_FINGER", ([0, 0, 0.03], [0.012, 0.006, 0.03]))
    return {"augur_gripper": palm, "augur_finger_a": finger, "augur_finger_b": finger}
COLORS = {"gripper": (0.16, 0.16, 0.18), "object": (0.92, 0.5, 0.12), "prop": (0.55, 0.45, 0.35)}
_CORNERS = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float)
_FACES = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
_MJ_TO_AUGUR = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])  # robot_sim: a direction (x, y, z)_mj is (x, z, -y) in Augur


def scene_boxes(rollout: dict) -> list:
    """Per rollout frame, the boxes to draw: (centre (3,), axes (3, 3) as columns in the world, half sizes (3,), rgb).
    The grippers (robot_sim.add_grippers), robot_task's objects and props, and robot_sim's held test box; the rest of
    the robot (its meshes) is not drawn."""
    from scipy.spatial.transform import Rotation

    bodies = rollout["bodies"]
    frames = np.asarray(rollout["frames"], float).reshape(len(rollout["frames"]), len(bodies), 7)
    parts = [(bodies.index(b), np.array(c, float), np.array(h, float), COLORS["gripper"])
             for b in bodies for key, (c, h) in gripper_parts().items() if b.endswith(key)]
    outcome = rollout.get("outcome") or {}
    fixed = []
    for o in outcome.get("objects") or []:
        if o.get("asset"):  # a generated asset: draw_meshes draws it
            continue
        for part in o.get("parts_augur") or []:
            yaw = part["yaw"]
            r = _MJ_TO_AUGUR @ np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1.0]])
            fixed.append((np.array(part["center"], float), r, np.array(part["half_mj"], float), COLORS["prop"]))
    movers = []
    objs = rollout.get("objects") or {}
    movable = {o["name"]: o for o in outcome.get("objects") or [] if not o.get("fixed")}
    for n, name in enumerate(objs.get("names") or []):
        if movable[name].get("asset"):  # a generated object: moving_meshes draws it
            continue
        movers.append((np.array([f[n] for f in objs["frames"]], float), np.array(movable[name]["size"], float) / 2,
                       tuple(movable[name].get("color") or COLORS["object"])))
    if rollout.get("held_object"):  # robot_sim.simulate(hold=...)
        movers.append((np.array(rollout["held_object"]["frames"], float), np.array(rollout["held_object"]["size_m"], float) / 2,
                       COLORS["object"]))
    out = []
    for t in range(len(frames)):
        boxes = list(fixed)
        for b, c, h, rgb in parts:
            pose = frames[t, b]
            r = Rotation.from_quat(pose[3:]).as_matrix()  # body axes in the world, as camera_matrices reads them
            boxes.append((pose[:3] + r @ c, r, h, rgb))
        for poses, half, rgb in movers:
            pose = poses[t]
            boxes.append((pose[:3], Rotation.from_quat(pose[3:]).as_matrix(), half, rgb))
        out.append(boxes)
    return out


def scene_meshes(rollout: dict) -> list:
    """The generated assets among robot_task's props (assets.py), placed: [(vertices (Augur world), faces, colours)]."""
    import assets

    return [assets.placed(o["asset"]["glb"], o["asset"]["transform_augur"])
            for o in (rollout.get("outcome") or {}).get("objects") or [] if o.get("asset") and o.get("fixed")]


def moving_meshes(rollout: dict, t: int) -> list:
    """The generated objects robot_task moves (picked parts), at rollout frame t: [(vertices (Augur world), faces,
    colours)], each decimated (assets.load_small) and carried by its body's pose."""
    import assets
    from scipy.spatial.transform import Rotation

    objs = rollout.get("objects") or {}
    out = []
    for o in (rollout.get("outcome") or {}).get("objects") or []:
        if o.get("fixed") or not o.get("asset") or o["name"] not in (objs.get("names") or []):
            continue
        pose = np.asarray(objs["frames"][t][objs["names"].index(o["name"])], float)
        fit, local = assets.load_small(o["asset"]["glb"]), np.asarray(o["asset"]["local_mj"], float)
        body = fit["vertices"] @ local[:3, :3].T + local[:3, 3]  # MuJoCo body frame; the pose turns it into the world
        out.append((body @ Rotation.from_quat(pose[3:]).as_matrix().T + pose[:3], fit["faces"], fit["colors"]))
    return out


def draw_meshes(frames: np.ndarray, depths: np.ndarray, w2c: np.ndarray, k: np.ndarray, meshes) -> None:
    """Static meshes (scene_meshes) into every frame where nearer than its depth, both updated in place: one Open3D
    ray per pixel, the hit's colour interpolated from the vertex colours and shaded by its angle to the ray."""
    if not meshes:
        return
    import open3d as o3d

    scene = o3d.t.geometry.RaycastingScene()
    for vertices, faces, _ in meshes:
        scene.add_triangles(o3d.core.Tensor(np.asarray(vertices, np.float32)), o3d.core.Tensor(np.asarray(faces, np.uint32)))
    h, w = frames.shape[1:3]
    u, v = np.meshgrid(np.arange(w, dtype=float), np.arange(h, dtype=float))
    rays_cam = np.stack([u.ravel(), v.ravel(), np.ones(u.size)], 1) @ np.linalg.inv(k).T  # camera z = 1: t_hit is z-depth
    for i in range(len(frames)):
        rot, t = w2c[i][:3, :3], w2c[i][:3, 3]
        dirs = rays_cam @ rot  # camera to world: rot.T @ d per ray
        rays = np.concatenate([np.broadcast_to(-rot.T @ t, dirs.shape), dirs], 1).astype(np.float32)
        hit = scene.cast_rays(o3d.core.Tensor(rays))
        z = hit["t_hit"].numpy()
        depth, frame = depths[i].reshape(-1), frames[i].reshape(-1, 3)  # views: writes land in the stacks
        near = np.isfinite(z) & (z > 0.03) & (z < depth)
        if not near.any():
            continue
        geometry, triangle = hit["geometry_ids"].numpy()[near], hit["primitive_ids"].numpy()[near]
        bary = hit["primitive_uvs"].numpy()[near]  # Embree: p = (1 - u - v) p0 + u p1 + v p2
        weights = np.c_[1 - bary.sum(1), bary]
        color = np.zeros((near.sum(), 3))
        for g, (_, faces, colors) in enumerate(meshes):
            mine = geometry == g
            color[mine] = (np.asarray(colors)[np.asarray(faces)[triangle[mine]]] * weights[mine, :, None]).sum(1)
        d = dirs[near] / np.linalg.norm(dirs[near], axis=1, keepdims=True)
        shade = 0.55 + 0.45 * np.abs((hit["primitive_normals"].numpy()[near] * d).sum(1))
        frame[near] = np.clip(color * shade[:, None] * 255 + 0.5, 0, 255).astype(np.uint8)
        depth[near] = z[near]


def draw_boxes(frame: np.ndarray, depth: np.ndarray, w2c: np.ndarray, k: np.ndarray, boxes) -> np.ndarray:
    """Flat-shaded boxes into `frame` (uint8, in place) where they are nearer than `depth` (the splat's).
    Faces are clipped at a near plane 3 cm in front of the camera, so a long counter beside the robot stays drawn.
    ponytail: a numpy loop over triangles."""
    h, w = frame.shape[:2]
    zbuf = np.array(depth, np.float32)
    fx, fy, cx, cy = k[0, 0], k[1, 1], k[0, 2], k[1, 2]
    near = 0.03
    for centre, axes, half, rgb in boxes:
        world = centre + (_CORNERS * half) @ axes.T
        cam = world @ w2c[:3, :3].T + w2c[:3, 3]
        if (cam[:, 2] < near).all():
            continue
        for quad in _FACES:
            a, b, c = cam[quad[0]], cam[quad[1]], cam[quad[3]]
            normal = np.cross(b - a, c - a)
            shade = 0.35 + 0.65 * abs(normal @ a) / (np.linalg.norm(normal) * np.linalg.norm(a) + 1e-9)
            color = (np.asarray(rgb) * 255 * shade).astype(np.uint8)
            poly = []  # Sutherland-Hodgman against z >= near
            for i in range(4):
                p, q = cam[quad[i]], cam[quad[(i + 1) % 4]]
                if p[2] >= near:
                    poly.append(p)
                if (p[2] >= near) != (q[2] >= near):
                    poly.append(p + (q - p) * (near - p[2]) / (q[2] - p[2]))
            if len(poly) < 3:
                continue
            poly = np.array(poly)
            u, v, z = fx * poly[:, 0] / poly[:, 2] + cx, fy * poly[:, 1] / poly[:, 2] + cy, poly[:, 2]
            for tri in ((0, i, i + 1) for i in range(1, len(poly) - 1)):  # fan
                tu, tv, tz = u[list(tri)], v[list(tri)], z[list(tri)]
                c0, c1 = max(int(np.floor(tu.min())), 0), min(int(np.ceil(tu.max())), w - 1)
                r0, r1 = max(int(np.floor(tv.min())), 0), min(int(np.ceil(tv.max())), h - 1)
                if c0 > c1 or r0 > r1:
                    continue
                area = (tu[1] - tu[0]) * (tv[2] - tv[0]) - (tu[2] - tu[0]) * (tv[1] - tv[0])
                if abs(area) < 1e-9:
                    continue
                pu, pv = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
                w0 = ((tu[1] - pu) * (tv[2] - pv) - (tu[2] - pu) * (tv[1] - pv)) / area
                w1 = ((tu[2] - pu) * (tv[0] - pv) - (tu[0] - pu) * (tv[2] - pv)) / area
                w2 = 1 - w0 - w1
                inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                if not inside.any():
                    continue
                zz = 1 / (w0 / tz[0] + w1 / tz[1] + w2 / tz[2])  # perspective-correct depth
                patch = zbuf[r0:r1 + 1, c0:c1 + 1]
                hit = inside & (zz < patch)
                patch[hit] = zz[hit]
                frame[r0:r1 + 1, c0:c1 + 1][hit] = color
    return frame


def write_mp4(frames, fps: int, path: Path) -> Path:
    """RGB uint8 frames (N, H, W, 3) to an H.264 MP4 with the LeRobot video settings, through ffmpeg
    (lerobot_export.Encoder: libx264, yuv420p, GOP 2, CRF 23). H and W must be even."""
    from lerobot_export import Encoder

    frames = np.asarray(frames, np.uint8)
    encoder = Encoder(Path(path), (frames.shape[2], frames.shape[1]), fps)
    for frame in frames:
        encoder.write(np.ascontiguousarray(frame))
    encoder.close()
    return Path(path)


def head_video(job, rollout_path, out_mp4, fps: int = 10, size=SIZE, device: str = "cuda") -> dict:
    """The rollout robot's head camera over the job's splat (clean/scene-splat-clean.ply, else scene-splat.ply)
    at `fps`, as out_mp4; the metadata goes to out_mp4 with a .json suffix and is returned."""
    job, rollout_path, out_mp4 = Path(job), Path(rollout_path), Path(out_mp4)
    width, height = size = (int(size[0]), int(size[1]))
    if width % 2 or height % 2 or min(size) < 32:
        raise ValueError("size: even width and height, at least 32 px (H.264 yuv420p; gsplat's smallest render)")
    rollout = json.loads(rollout_path.read_text())
    if rollout.get("robot") not in MOUNTS:
        raise ValueError(f"no head camera for robot {rollout.get('robot')!r}; these have one: {sorted(MOUNTS)}")
    splat = next((p for p in (job / "clean" / "scene-splat-clean.ply", job / "scene-splat.ply") if p.is_file()), None)
    if splat is None:
        raise FileNotFoundError(f"{job} has no scene-splat.ply")
    refinement = json.loads((job / "reconstruction.json").read_text()).get("gaussian_refinement") or {}
    antialiased = refinement.get("rasterize_mode") == "antialiased"  # draw it the way it was fitted
    mount = MOUNTS[rollout["robot"]]
    picks = pick_frames(len(rollout["frames"]), rollout["fps"], fps)
    w2c = camera_matrices(rollout, mount)[picks]
    k = intrinsics(size)
    drawn = render(splat, w2c, k, size, antialiased, device)
    draw_meshes(drawn["frames"], drawn["depth"], w2c, k, scene_meshes(rollout))  # generated assets (tables) first
    boxes = scene_boxes(rollout)
    for i, t in enumerate(picks):  # the simulated grippers, objects and props, where nothing in the scan hides them
        draw_meshes(drawn["frames"][i:i + 1], drawn["depth"][i:i + 1], w2c[i:i + 1], k, moving_meshes(rollout, t))
        draw_boxes(drawn["frames"][i], drawn["depth"][i], w2c[i], k, boxes[t])
    write_mp4(drawn["frames"], fps, out_mp4)
    meta = {
        "schema": "augur.robot-camera.v1", "path": str(out_mp4), "frames": len(picks), "fps": fps, "size": [width, height],
        "K": np.round(k, 4).tolist(), "K_convention": "pixel centres at integers (capture_import); the renderers get K + 0.5 px",
        "hfov_deg": HFOV_DEG,
        "mount": {"robot": rollout["robot"], "body": mount[0], "offset_m": list(mount[1]), "pitch_down_deg": mount[2],
                  "frame": "offset in the body's MJCF frame (x forward, y left, z up); pitched about its +Y, below its +X"},
        "camera": "OpenCV world-to-camera (x right, y down, z forward) in the Augur world (metres, +Y up)",
        "world_to_camera": np.round(w2c[:, :3], 5).tolist(),
        # video frame i shows rollout frame rollout_frames[i], at t = rollout_frames[i] / rollout_fps
        "rollout": str(rollout_path), "rollout_fps": rollout["fps"], "rollout_frames": picks.tolist(),
        "splat": str(splat), "job": job.name, "rasterize_mode": "antialiased" if antialiased else "classic",
        "coverage": drawn["coverage"],
        "device": device, "gpu_wait_s": round(drawn["gpu_wait_s"], 1), "render_s": round(drawn["render_s"], 2),
        "synthetic": True,
        "note": "novel views of a real capture along a simulated rollout, with the simulated grippers, objects and props drawn "
                "as flat-shaded boxes and generated assets as their vertex-coloured meshes, "
                + ("hidden behind the scan where it is nearer" if device != "cpu" else
                   "drawn over the scan everywhere (the CPU preview has no splat depth, so walls do not hide them)")
                + "; the rest of the robot's body is not drawn, unscanned space is black",
    }
    out_mp4.with_suffix(".json").write_text(json.dumps(meta))
    return meta


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("job", type=Path, help="finished spatial job folder")
    parser.add_argument("rollout", type=Path, help="rollout.json from robot_sim.py")
    parser.add_argument("out", type=Path, help="the .mp4 to write; its metadata goes next to it as .json")
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument("--size", default="224x224", help="WIDTHxHEIGHT, even")
    parser.add_argument("--cpu", action="store_true", help="draw with compact.render_cpu (slow; no GPU, no lock)")
    a = parser.parse_args()
    meta = head_video(a.job, a.rollout, a.out, a.fps, [int(v) for v in a.size.lower().split("x")], "cpu" if a.cpu else "cuda")
    print(json.dumps({key: value for key, value in meta.items() if key not in ("world_to_camera", "rollout_frames", "coverage")}, indent=2))
