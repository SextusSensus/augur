"""Self-check for spatial/service/robot_camera.py: the head camera's axes and centre from robot_sim's own
frame conventions (yaw 0 faces +X, +Y up), projection (OpenCV: right is +u, down is +v), K, frame
subsampling, and where torch and plyfile exist, a CPU head video of a tiny splat (a wall: green above
the camera, red on the robot's left, blue on its right) decoded back to check nothing is mirrored or flipped.
With a finished spatial job it also draws the held-out capture cameras (clean_check's: the capture pose
corrected by the fit's correction at the training frame before it) through robot_camera.render with the
published K and scores them against the photos; on the CPU by default, --gpu takes the GPU lock instead.
  python -I local/test_robot_camera.py
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_robot_camera.py [<job_dir> [--gpu]]
"""
import json
import math
import sys
import tempfile
from pathlib import Path

try:
    import numpy as np
    import scipy  # noqa: F401  (camera_matrices reads quaternions with it)
except ImportError:
    print("SKIP: numpy/scipy are not installed, so robot_camera.py was not checked")
    sys.exit(0)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
import robot_camera as rc  # noqa: E402
import robot_sim as rs  # noqa: E402

P = np.array([1.0, 0.8, -2.0])  # a body somewhere in the Augur world


def rollout_of(yaw: float, frames: int = 1, robot: str = "g1", body: str = "pelvis") -> dict:
    """One body standing at P, yawed like robot_sim yaws a robot (its MuJoCo quaternion turned into Augur's)."""
    q = rs.quat_to_augur_xyzw(rs.yaw_quat(yaw))
    return {"robot": robot, "fps": 50, "bodies": [body], "frames": [[*P, *q]] * frames}


def test_axes():
    a = math.radians(25)
    for yaw in (0.0, math.pi / 2, 2.0):
        w2c = rc.camera_matrices(rollout_of(yaw), ("pelvis", (0.1, 0.0, 0.5), 25.0))[0]
        r = w2c[:3, :3]
        heading = np.array([math.cos(yaw), 0.0, -math.sin(yaw)])  # robot_sim: yaw about +Y, 0 = facing +X
        assert np.allclose(r @ r.T, np.eye(3)) and np.isclose(np.linalg.det(r), 1)
        assert np.allclose(r[2], math.cos(a) * heading + [0, -math.sin(a), 0]), (yaw, r[2])  # looks ahead, 25 deg down
        assert np.allclose(r[0], np.cross(heading, [0, 1, 0])), (yaw, r[0])  # x: the robot's right
        assert np.allclose(-r.T @ w2c[:3, 3], P + 0.1 * heading + [0, 0.5, 0])  # 10 cm ahead of the body, 50 cm up


def test_projection():
    k = rc.intrinsics((224, 224))
    assert np.allclose(k, [[112, 0, 111.5], [0, 112, 111.5], [0, 0, 1]])  # 90 deg across, centres at integers
    w2c = rc.camera_matrices(rollout_of(0.0), ("pelvis", (0.0, 0.0, 0.0), 0.0))[0]  # level, at P, facing +X

    def pixel(point):
        c = w2c[:3, :3] @ point + w2c[:3, 3]
        return (k @ c)[:2] / c[2]

    assert np.allclose(pixel(P + [2, 0, 0]), [111.5, 111.5])  # straight ahead: the image centre
    assert np.allclose(pixel(P + [2, 1, -2]), [-0.5, 55.5])  # 2 m to the left (-Z) and 1 m up: left edge, upper half
    assert np.allclose(pixel(P + [2, -1, 1]), [167.5, 167.5])  # right and down


def test_pick_frames():
    assert rc.pick_frames(1001, 50, 10).tolist() == list(range(0, 1001, 5))
    assert rc.pick_frames(1, 50, 10).tolist() == [0]
    fifteen = rc.pick_frames(1001, 50, 15)
    assert len(fifteen) == 301 and fifteen[-1] == 1000 and np.abs(fifteen - np.arange(301) * 50 / 15).max() <= 0.5
    for bad in (0, 60):
        try:
            rc.pick_frames(1001, 50, bad)
        except ValueError:
            continue
        raise AssertionError(f"fps {bad} was accepted")


def wall_splat(path: Path, eye) -> None:
    """Gaussian discs on the plane 2 m ahead (+X) of the camera centre `eye`: green above its height, below
    it red to its left (a robot facing +X has its left at -Z) and blue to its right."""
    from plyfile import PlyData, PlyElement

    y, z = (g.ravel() for g in np.meshgrid(eye[1] + np.arange(-7, 3, 0.1), eye[2] + np.arange(-6, 6, 0.1)))
    rgb = np.where((y > eye[1])[:, None], [0, 1, 0], np.where((z < eye[2])[:, None], [1, 0, 0], [0, 0, 1]))
    names = ["x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", "opacity", "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3"]
    rows = np.zeros(len(y), [(name, "f4") for name in names])
    rows["x"], rows["y"], rows["z"] = eye[0] + 2.0, y, z
    for c in range(3):
        rows[f"f_dc_{c}"] = (rgb[:, c] - 0.5) / 0.28209479177387814
    rows["opacity"], rows["scale_0"], rows["scale_1"], rows["scale_2"], rows["rot_0"] = 6.0, math.log(0.01), math.log(0.06), math.log(0.06), 1.0
    PlyData([PlyElement.describe(rows, "vertex")]).write(str(path))


def test_cpu_video():
    try:
        import plyfile  # noqa: F401
        import torch  # noqa: F401
    except ImportError:
        print("SKIP test_cpu_video: needs torch and plyfile")
        return
    import capture_import

    if not capture_import.ffmpeg():
        print("SKIP test_cpu_video: needs ffmpeg")
        return
    from lerobot_export import decode

    with tempfile.TemporaryDirectory() as tmp:
        job = Path(tmp) / "job"
        job.mkdir()
        rollout = rollout_of(0.0, frames=3)
        w2c = rc.camera_matrices(rollout, rc.MOUNTS["g1"])[0]
        wall_splat(job / "scene-splat.ply", -w2c[:3, :3].T @ w2c[:3, 3])
        (job / "reconstruction.json").write_text(json.dumps({"gaussian_refinement": {"rasterize_mode": "classic"}}))
        (job / "rollout.json").write_text(json.dumps(rollout))
        meta = rc.head_video(job, job / "rollout.json", Path(tmp) / "head.mp4", fps=25, size=(64, 48), device="cpu")
        assert meta["frames"] == 2 and meta["rollout_frames"] == [0, 2] and meta["gpu_wait_s"] == 0.0
        assert json.loads((Path(tmp) / "head.json").read_text())["K"] == meta["K"]
        assert min(meta["coverage"]) > 0.95, meta["coverage"]  # the wall fills the view
        image = next(decode(Path(tmp) / "head.mp4", [0], (64, 48))).astype(float) / 255
    # The horizon (eye height on the wall) is at v = cy - f tan 25 deg = 23.5 - 32 * 0.466 = 8.6: green above
    # it (a camera pitched up would put it at v = 38.4). The left/right split is at u = cx = 31.5.
    top, left, right = image[:6, 8:56].mean((0, 1)), image[14:, :26].mean((0, 1)), image[14:, 38:].mean((0, 1))
    assert top[1] > 0.8 and top[0] < 0.2 and top[2] < 0.2, top
    assert left[0] > 0.8 and left[1] < 0.2 and left[2] < 0.2, left  # the robot's left on the image's left
    assert right[2] > 0.8 and right[0] < 0.2 and right[1] < 0.2, right


def capture_check(job: Path, device: str = "cpu", scale: float = 0.25, count: int = 12) -> dict:
    """PSNR of the job's splats (the original fit, and the one head_video uses) from held-out capture cameras,
    drawn through robot_camera.render with the published K at `scale` (clean_check's views and size)."""
    import clean_check as cc

    request = json.loads((job / "request.json").read_text())
    recon = json.loads((job / "reconstruction.json").read_text())
    antialiased = (recon.get("gaussian_refinement") or {}).get("rasterize_mode") == "antialiased"
    held = list(request.get("holdout_views") or [])
    train = [i for i in range(len(request["image_urls"])) if i not in set(held)]
    fitted = np.asarray(recon["extrinsic"], np.float64)
    fitted = np.concatenate([fitted[:, :3, :4], np.tile([[[0, 0, 0, 1.0]]], (len(fitted), 1, 1))], axis=1)
    capture = np.asarray(request["extrinsics"], np.float64)
    position = {frame: p for p, frame in enumerate(train)}
    if float(np.median([np.abs(capture[f][:3] - fitted[p][:3]).max() for f, p in list(position.items())[::50]])) > 0.5:
        capture = np.linalg.inv(capture)  # camera-to-world in this request (clean_check's test)
    k0 = recon["intrinsic"][0]
    width, height = int(round(2 * k0[0][2] * scale)), int(round(2 * k0[1][2] * scale))
    picks = [held[i] for i in np.linspace(0, len(held) - 1, min(count, len(held))).round().astype(int)] if held else []
    frames, views, ks = [], [], []
    for frame in picks:
        previous = max((f for f in position if f < frame), default=None)
        if previous is not None:
            frames.append(frame)
            views.append(capture[frame] @ np.linalg.inv(capture[previous]) @ fitted[position[previous]])
            k = np.array(request["intrinsics"][frame], np.float64)
            k[:2, 2] = (k[:2, 2] + 0.5) * scale - 0.5  # the published K at `scale`: centres still at integers
            k[0, 0], k[1, 1] = k[0, 0] * scale, k[1, 1] * scale
            ks.append(k)
    truth = [cc.photo(request, frame, width, height) for frame in frames]
    report = {"job": job.name, "device": device, "size": [width, height], "views": frames}
    for name, path in (("original", job / "scene-splat.ply"), ("clean", job / "clean" / "scene-splat-clean.ply")):
        if path.is_file():
            drawn = rc.render(path, np.array(views), np.array(ks), (width, height), antialiased, device)
            psnr = [round(cc.psnr(image / 255.0, photo), 3) for image, photo in zip(drawn["frames"], truth)]
            report[name] = {"psnr": psnr, "mean": round(float(np.mean(psnr)), 3), "render_s": round(drawn["render_s"], 1),
                            "gpu_wait_s": round(drawn["gpu_wait_s"], 1)}
            if name == "original":
                first = drawn["frames"][0] / 255.0
    if device == "cpu":  # the same view through clean_check.render, which scales K its own way: the same picture
        reference = cc.render(cc.gaussians(job / "scene-splat.ply"), views[0], cc.scaled_k(request["intrinsics"][frames[0]], scale),
                              width, height, antialiased)
        report["max_abs_diff_vs_clean_check"] = round(float(np.abs(reference - first).max()), 4)
        assert report["max_abs_diff_vs_clean_check"] <= 1 / 255, report
    assert report["original"]["mean"] > 17, report  # a mirrored or shifted camera scores ~10-13 dB here
    return report


def test_draw_meshes():
    """A generated asset (draw_meshes): drawn with its colour and depth where nearer than the scan, hidden where not."""
    try:
        import open3d  # noqa: F401
    except ImportError:
        return print("skip draw_meshes: no open3d")
    k = rc.intrinsics((64, 64))
    quad = np.array([[-1, -1, 2], [1, -1, 2], [1, 1, 2], [-1, 1, 2]], float)  # 2 m ahead of an OpenCV camera at the origin
    frames, depths = np.zeros((2, 64, 64, 3), np.uint8), np.full((2, 64, 64), np.inf, np.float16)
    depths[1] = 1.0  # frame 1: the scan is nearer than the quad everywhere
    rc.draw_meshes(frames, depths, np.repeat(np.eye(4)[None], 2, 0), k, [(quad, np.array([[0, 1, 2], [0, 2, 3]]), np.tile([0.0, 1.0, 0.0], (4, 1)))])
    assert frames[0, 32, 32].tolist() == [0, 255, 0] and abs(float(depths[0, 32, 32]) - 2.0) < 0.01, (frames[0, 32, 32], depths[0, 32, 32])
    assert frames[0, 1, 1].max() == 0 and not np.isfinite(depths[0, 1, 1])  # outside the quad (it spans +-26.6 deg)
    assert frames[1].max() == 0, "drawn over a nearer scan"


def test_draw_boxes_near_plane():
    """A long box beside the camera, partly behind it, is clipped at the near plane, not dropped whole."""
    k = rc.intrinsics((64, 64))
    frame, depth = np.zeros((64, 64, 3), np.uint8), np.full((64, 64), np.inf, np.float32)
    counter = (np.array([0.6, 0.3, 0.5]), np.eye(3), np.array([0.2, 0.1, 2.0]), (1.0, 0.0, 0.0))  # z from -1.5 to 2.5 m
    rc.draw_boxes(frame, depth, np.eye(4), k, [counter])
    assert frame[..., 0].max() > 0 and frame[..., 1].max() == 0, "a box crossing the near plane vanished"
    far = (np.array([0.0, 0.0, -3.0]), np.eye(3), np.array([0.2, 0.2, 0.2]), (0.0, 1.0, 0.0))  # wholly behind
    rc.draw_boxes(frame, depth, np.eye(4), k, [far])
    assert frame[..., 1].max() == 0, "drew a box behind the camera"


if __name__ == "__main__":
    test_axes()
    test_projection()
    test_pick_frames()
    test_draw_meshes()
    test_draw_boxes_near_plane()
    test_cpu_video()
    print("robot_camera self-check ok")
    if len(sys.argv) > 1:
        print(json.dumps(capture_check(Path(sys.argv[1]), "cuda" if "--gpu" in sys.argv else "cpu"), indent=1))
