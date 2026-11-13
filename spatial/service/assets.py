"""Generated objects (Augur object jobs: text -> FLUX -> TRELLIS.2 -> GLB) as props in a scanned world.

robot_task puts an asset where a plan asks, stretched to the plan's size: its footprint (the GLB's X and Z) to
[width, depth] and the height of its top surface to the plan's height. The simulator collides with boxes at
that size (a table: a 4 cm top and four legs); the asset is what robot_camera draws. Assets are synthetic.

GLB frame: glTF, +Y up, the object inside the unit cube (object_worker.py's aabb). Augur world: metres, +Y up.
"""
from __future__ import annotations

import io
import json
import os
import re
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

JOB_ID = re.compile(r"[0-9a-f]{32}")
# The object worker's models, as their model cards state (checked 2026-11-11 in the object venv's HF cache).
MODELS = {"text": ["FLUX.1-schnell (Apache-2.0; image from the prompt)",
                   "RMBG-2.0 (Bria, CC BY-NC 4.0: non-commercial; background removal)",
                   "TRELLIS.2-4B (MIT; image to 3D)", "DINOv3 ViT-L/16 (Meta DINOv3 License; TRELLIS.2's image features)"]}
MODELS["image"] = MODELS["text"][1:]
# Office objects, at real sizes: a generated mesh is scaled uniformly until its longest side is longest_m, and the
# simulator collides with its scaled bounding box at mass_kg. "pick": the 0-8 cm gripper can close across it from
# above (robot_sim.GRIP_OPEN_M); the rest are props (fixed). Sizes and masses are typical products, not measured.
# "note", "fragile" and "max_grip_n" (a pick's grip cap, N per pad) go into each episode's provenance (robot_task: the
# object's asset).
CATALOGUE = {
    "stapler": {"prompt": "black metal office desk stapler", "longest_m": 0.16, "mass_kg": 0.25, "pick": True},
    "pen": {"prompt": "blue ballpoint pen", "longest_m": 0.14, "mass_kg": 0.01, "pick": True, "lie_flat": True},
    "paper_cup": {"prompt": "white paper coffee cup without a lid", "longest_m": 0.09, "mass_kg": 0.25, "pick": True, "fragile": True,
                  # the lowest cap that held through the hallway carry (Galbot One Golf, top grasp, 2026-11-12): 4 and 6 N
                  # let it slide out; at 8 N the jaws read about 10 N median (the servo joint's friction and the load add)
                  "max_grip_n": 8.0,
                  "note": "mass of a full cup (about 240 ml). Crushable: a pick caps the gripper's servo at max_grip_n per pad "
                          "(approximate on a maker's gripper; the contact force read can exceed it), but the simulator still "
                          "holds a rigid box, so the cup's own give is not modelled"},
    "mouse": {"prompt": "black wireless computer mouse", "longest_m": 0.11, "mass_kg": 0.1, "pick": True, "lie_flat": True},
    "paper_ream": {"prompt": "one ream of white letter-size printer paper lying flat on its large face: a thin rectangular block of "
                            "500 sheets, about 5 cm thick, in a printed paper wrapper", "longest_m": 0.28, "mass_kg": 2.3, "pick": False},
    "keyboard": {"prompt": "black computer keyboard", "longest_m": 0.44, "mass_kg": 0.6, "pick": False},
    "monitor": {"prompt": "flat computer monitor on a stand", "longest_m": 0.55, "mass_kg": 4.0, "pick": False},
    "chair": {"prompt": "black mesh office chair on wheels", "longest_m": 1.0, "mass_kg": 12.0, "pick": False},
}
GLB_TO_BODY = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])  # GLB (X, Y up, Z) -> MuJoCo body (x, y, z up)


def data_root(job: Path | None) -> Path:
    """The server's storage root: <root>/spatial-jobs/<id> is a job, <root>/model-delivery/<id>/ an object's GLB."""
    return Path(job).resolve().parents[1] if job else Path(os.environ.get("AUGUR_DATA_ROOT", "/data/local"))


def find(asset: str, job: Path | None) -> tuple[Path, dict]:
    """(GLB path, provenance) for an object job id or a GLB path."""
    root = data_root(job)
    if JOB_ID.fullmatch(str(asset)):
        found = sorted((root / "model-delivery" / asset).glob("*.glb"))
        if not found:
            raise ValueError(f"object job {asset} has no GLB in {root / 'model-delivery' / asset} (not finished?)")
        path = root / "model-jobs" / asset / "request.json"
        request = json.loads(path.read_text()) if path.is_file() else {}
        request = request.get("request", request)  # the POST body, or its "request"
        mode = request.get("mode", "text")
        return found[0], {"object_job": asset, "prompt": request.get("prompt"), "mode": mode, "quality": request.get("quality"),
                          "models": MODELS.get(mode, MODELS["text"]), "synthetic": True}
    path = Path(asset)
    if path.suffix.lower() != ".glb" or not path.is_file():
        raise ValueError(f"asset {asset!r} is neither an object job id nor a .glb file")
    return path, {"glb": str(path), "synthetic": True}


def _webp_texture(path: Path):
    """The base colour texture of a GLB whose images are WebP (EXT_texture_webp, as the object worker writes)."""
    from PIL import Image

    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + n])
    binary = data[20 + n + 8:]
    material = (doc.get("materials") or [{}])[0].get("pbrMetallicRoughness", {})
    texture = doc["textures"][material["baseColorTexture"]["index"]]
    source = texture.get("source", texture.get("extensions", {}).get("EXT_texture_webp", {}).get("source"))
    view = doc["bufferViews"][doc["images"][source]["bufferView"]]
    start = view.get("byteOffset", 0)
    return Image.open(io.BytesIO(binary[start:start + view["byteLength"]])).convert("RGB")


@lru_cache(maxsize=8)
def load(path: str) -> dict:
    """One mesh from the GLB: vertices and faces (GLB frame), vertex colours 0-1 sampled from its base colour
    texture, its bounds, and the fit robot_task uses: top_y, the height of the top surface (median first hit of
    rays cast straight down over the middle 60 % of the footprint), and flat_top, the share of the footprint
    (its middle 90 %) whose first hit is within 2 % of the height of that surface (a rectangular table: ~1)."""
    import open3d as o3d
    import trimesh
    from trimesh.visual.color import uv_to_color

    mesh = trimesh.load(path, force="mesh", process=False)
    vertices, faces = np.asarray(mesh.vertices, float), np.asarray(mesh.faces, np.int64)
    visual = mesh.visual
    if getattr(visual, "kind", None) == "texture" and getattr(visual, "uv", None) is not None:
        material = visual.material
        if getattr(material, "baseColorTexture", None) is None:
            material.baseColorTexture = _webp_texture(Path(path))
        colors = uv_to_color(visual.uv, material.baseColorTexture)[:, :3] / 255.0
    else:
        colors = np.asarray(visual.to_color().vertex_colors, float)[:, :3] / 255.0
    lo, hi = vertices.min(0), vertices.max(0)
    ext = hi - lo
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.core.Tensor(vertices.astype(np.float32)), o3d.core.Tensor(faces.astype(np.uint32)))
    gx, gz = np.meshgrid(np.linspace(0.05, 0.95, 31), np.linspace(0.05, 0.95, 31))
    top0 = hi[1] + 0.1 * ext[1]
    rays = np.c_[lo[0] + gx.ravel() * ext[0], np.full(gx.size, top0), lo[2] + gz.ravel() * ext[2],
                 np.zeros(gx.size), -np.ones(gx.size), np.zeros(gx.size)].astype(np.float32)
    hit_y = top0 - scene.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()
    middle = (np.abs(gx.ravel() - 0.5) <= 0.3) & (np.abs(gz.ravel() - 0.5) <= 0.3) & np.isfinite(hit_y)
    if not middle.any():
        raise ValueError(f"{path}: nothing under the middle of its footprint (not a table-like object?)")
    top_y = float(np.median(hit_y[middle]))
    flat = float(np.mean(np.abs(hit_y - top_y) < 0.02 * ext[1]))
    return {"vertices": vertices, "faces": faces, "colors": colors, "lo": lo, "hi": hi, "top_y": top_y, "flat_top": flat}


def matrix(fit: dict, size, floor_augur, yaw: float) -> np.ndarray:
    """4x4 from the GLB frame to the Augur world: the footprint (X, Z) stretched to size[0] x size[1], the top
    surface lifted to size[2] above the lowest point, standing at floor_augur (centre of the footprint, on the
    floor), turned by yaw about +Y (robot_task's yaw: the same turn as MuJoCo's about its +Z)."""
    lo, hi = fit["lo"], fit["hi"]
    scale = np.array([size[0] / (hi[0] - lo[0]), size[2] / (fit["top_y"] - lo[1]), size[1] / (hi[2] - lo[2])])
    c, s = np.cos(yaw), np.sin(yaw)
    turn = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    m = np.eye(4)
    m[:3, :3] = turn * scale  # turn @ diag(scale)
    m[:3, 3] = np.asarray(floor_augur, float) - m[:3, :3] @ np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    return m


LAY_DOWN = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])  # a quarter turn about the GLB's X: its +Y (up) becomes +Z


def body_fit(fit: dict, longest_m: float, lie_flat: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """For a movable object: (4x4 from the GLB frame to the MuJoCo body frame, half sizes of its collision box in
    that frame). Scaled uniformly so the longest side is longest_m; the body origin is the box centre. With the
    body unturned the GLB frame is the Augur world's (robot_sim's to_augur undoes GLB_TO_BODY). lie_flat: an object
    that rests on its side (a pen) but was generated standing (longest side up) is laid down first (LAY_DOWN)."""
    lo, hi = fit["lo"], fit["hi"]
    scale = longest_m / float((hi - lo).max())
    turn = LAY_DOWN if lie_flat and int(np.argmax(hi - lo)) == 1 else np.eye(3)
    m = np.eye(4)
    m[:3, :3] = GLB_TO_BODY @ turn * scale
    m[:3, 3] = -m[:3, :3] @ ((lo + hi) / 2)
    return m, np.abs(GLB_TO_BODY @ turn) @ ((hi - lo) * scale) / 2


@lru_cache(maxsize=16)
def load_small(path: str, faces: int = 6000) -> dict:
    """load(), decimated to about `faces` triangles (vertex colours kept): a moving object's mesh is ray cast into
    every video frame on its own, and 250 k triangles per frame per object is slow for no visible gain at 224 px."""
    import open3d as o3d

    fit = dict(load(path))
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(fit["vertices"]), o3d.utility.Vector3iVector(fit["faces"]))
    mesh.vertex_colors = o3d.utility.Vector3dVector(fit["colors"])
    if len(fit["faces"]) > faces:
        mesh = mesh.simplify_quadric_decimation(faces)
    fit.update(vertices=np.asarray(mesh.vertices), faces=np.asarray(mesh.triangles), colors=np.asarray(mesh.vertex_colors))
    return fit


def placed(path: str, m) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(vertices in the Augur world, faces, vertex colours) of the asset at `path` moved by `m` (matrix())."""
    fit = load(path)
    m = np.asarray(m, float)
    return fit["vertices"] @ m[:3, :3].T + m[:3, 3], fit["faces"], fit["colors"]
