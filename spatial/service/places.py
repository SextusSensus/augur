"""Named places in a scanned world, so that a prompt such as "go to the door" or "pick up the box on the table"
can be grounded to Augur-world coordinates: metres, +Y up, gravity-levelled, the frame of the job's
scene-splat.ply, scene-detail.ply and walk_path.json, and of robot_sim.py (which turns it into MuJoCo's +Z up).

A person, or Claude looking at the capture's photos, names the places. These tools make that easy and exact:
- contact_sheet: every N-th capture frame (<job>/inputs/*.jpg) with its index printed on it, to spot places;
- frame_png: one frame at full size under a labelled pixel grid, to read off the pixel (u, v) of a place, with
  places drawn where they project, to check a label from other frames;
- point_from_pixel: the Augur-world point seen at pixel (u, v) of frame k: a ray from that frame's camera onto
  scene-detail.ply (onto the LiDAR depth where the mesh has a hole), with the LiDAR depth at that pixel as a check;
- add, load, resolve: <job>/places.json;
- top_down: a map of the scan (robot_sim's heightfield) with an x/z metre grid, the recorded route and the places;
- surface_height: the floor or table top under a point in robot_sim's scene, to set an object on it there.

places.json: {"schema": "augur.places.v1", "frame": "augur world: metres, +Y up", "places": {name: {"position":
[x, y, z], "source": ..., "labelled_by": ...}}}. load() adds two automatic places from walk_path.json: the first
and last point of the recorded route (route_start, route_end). They sit at the walk's eye height, not on the
floor; a robot's walking goal uses x and z only. A stored place of the same name wins over them.

Cameras (checked on job a75bd90b, capture b55e9c11, over six fitted and three held-out frames: the mesh drawn
from these cameras lands on the photos within 0.8 px at the median, against 3.7 px from the raw ARKit poses,
and the ray depth is 1.3 cm from the LiDAR at the median pixel). Frame k is <job>/inputs/<file name of
request.json image_urls[k]>. Its camera
is OpenCV world-to-camera (x right, y down, looking along +Z) and K is in pixels of that image with pixel centres
at integers (reconstruction.json "intrinsics_convention"): pixel (u, v) is column u, row v, and u = 0 is the
middle of the first column, as numpy indexes the image.
- A fitted frame (reconstruction.json "fitted_views") uses the fit's own camera: reconstruction.json "extrinsic"
  and "intrinsic" at its position in fitted_views. That is the published world, and scene-detail.ply was fused
  from the fitted splat seen from exactly these cameras. The fit moved each ARKit pose a little (pose_refine;
  on a75bd90b 1.1 cm and 0.2 deg median, at most 2.2 cm and 0.7 deg, which is up to 10 px), so the capture
  pose is not used for these frames.
- A held-out frame (request.json "holdout_views") has only its capture camera (request.json "extrinsics"). In
  an ARKit world (reconstruction.json up_source "arkit_gravity", never re-levelled) that is already the
  published world. It gets the correction the fit gave its training neighbours, interpolated in capture time,
  the way the worker scores held-out frames (gaussian_refiner.interpolate_pose_corrections). Other worlds have
  no published camera for a held-out frame.
- LiDAR (request.json depth_urls[k]): z-depth of the same ARFrame (sync 0 ms), upright after depth_turns_cw,
  with its own K (depth_intrinsics[k]). Only pixels that collision_mesh.usable_depth accepts count.
Open3D's create_rays_pinhole puts pixel centres at +0.5 (gsplat's convention), so rays here are built from K
directly instead.

Runs in the models venv, CPU only:
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I places.py <job_dir> sheet /tmp/sheet.png --every 20
  ... places.py <job_dir> frame 120 /tmp/frame-120.png [--place door]
  ... places.py <job_dir> pick 120 361 642
  ... places.py <job_dir> add door --pixel 120 361 642 --by todd     (or --xyz X Y Z)
  ... places.py <job_dir> list | map /tmp/map.png | surface X Y Z
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

SCHEMA = "augur.places.v1"
FRAME = "augur world: metres, +Y up"
TOP_M = 1.17  # robot_sim's grid for its default robot, K1 (height + HEADROOM_M); pass another robot's own
SUPPORT_TOL_M = 0.05  # a surface this far above a point still counts as under it (scan noise)
LIDAR_AGREE_M, LIDAR_AGREE_FRAC = 0.05, 0.02  # mesh vs LiDAR depth at one pixel: agreement band (metres + share of depth)
DATA_ROOT = Path(os.environ.get("LOCAL_STORAGE_ROOT", "/data"))  # gs://local/... is DATA_ROOT/local/...


# ---- places.json --------------------------------------------------------------------------------------
def _point(xyz) -> np.ndarray:
    """x, y, z in metres from numbers or a "x,y,z" string."""
    if isinstance(xyz, str):
        xyz = xyz.replace(",", " ").split()
    try:
        p = np.asarray(xyz, float).reshape(-1)
    except (TypeError, ValueError):
        p = np.empty(0)
    if p.shape != (3,) or not np.isfinite(p).all():
        raise ValueError(f"expected x, y, z in metres, got {xyz!r}")
    return p


def _stored(job: Path) -> dict:
    path = job / "places.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text())
    if data.get("schema") != SCHEMA or data.get("frame") != FRAME:
        raise ValueError(f"{path} is not {SCHEMA} in the frame {FRAME!r}")
    return data["places"]


def load(job) -> dict:
    """name -> {"position": [x, y, z], "source", "labelled_by"}: route_start and route_end from walk_path.json,
    then every place in <job>/places.json (which wins on a shared name)."""
    job = Path(job)
    places = {}
    track = json.loads((job / "walk_path.json").read_text()).get("position") if (job / "walk_path.json").is_file() else None
    if track:
        for name, i, which in (("route_start", 0, "first"), ("route_end", -1, "last")):
            places[name] = {"position": [round(float(v), 4) for v in track[i]], "labelled_by": "auto",
                            "source": f"walk_path.json, {which} point of the recorded route (eye height)"}
    return {**places, **_stored(job)}


def add(job, name: str, xyz, source, labelled_by: str) -> dict:
    """Store a place in <job>/places.json, replacing one of the same name, and return it. xyz is Augur world;
    source records where it came from (point_from_pixel's result for a pixel); labelled_by is who named it.
    A point more than 1 m outside the scan's bounds is refused: a typo, or a point from another frame."""
    job, name, labelled_by = Path(job), str(name).strip(), str(labelled_by).strip()
    if not name or not labelled_by:
        raise ValueError("a place needs a name and labelled_by")
    p = _point(xyz)
    bounds = (json.loads((job / "reconstruction.json").read_text()).get("detail_mesh") or {}).get("bounds_m")
    if bounds and (np.any(p < np.asarray(bounds["min"]) - 1.0) or np.any(p > np.asarray(bounds["max"]) + 1.0)):
        raise ValueError(f"{name}: {p.tolist()} is more than 1 m outside the scan ({bounds['min']} to {bounds['max']})")
    places = _stored(job)
    places[name] = {"position": [round(float(v), 4) for v in p], "source": source, "labelled_by": labelled_by}
    # ponytail: read, change, replace; two people adding at the same instant keep only one of the two.
    part = job / f".places.{os.getpid()}.json"
    part.write_text(json.dumps({"schema": SCHEMA, "frame": FRAME, "places": places}, indent=2))
    part.replace(job / "places.json")
    return places[name]


def resolve(job, name_or_xyz) -> np.ndarray:
    """Augur-world [x, y, z] of a place's name, or of a point given as three numbers (or "x,y,z")."""
    if not isinstance(name_or_xyz, str):
        return _point(name_or_xyz)
    places = load(job)
    if name_or_xyz in places:
        return np.asarray(places[name_or_xyz]["position"], float)
    try:
        return _point(name_or_xyz)
    except ValueError:
        raise ValueError(f"unknown place {name_or_xyz!r}; this world has {sorted(places)}") from None


# ---- cameras ------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=4)
def _meta_at(job: str, _stamp) -> tuple[dict, dict]:
    return json.loads((Path(job) / "request.json").read_text()), json.loads((Path(job) / "reconstruction.json").read_text())


def _meta(job: Path) -> tuple[dict, dict]:
    """(request.json, reconstruction.json), parsed once per version of the files."""
    return _meta_at(str(job), tuple((job / name).stat().st_mtime_ns for name in ("request.json", "reconstruction.json")))


def frame_path(job, k: int) -> Path:
    """The capture frame k (request.json image_urls[k], in <job>/inputs)."""
    request, _ = _meta(Path(job))
    if not 0 <= k < len(request["image_urls"]):
        raise ValueError(f"frame {k} is not in 0..{len(request['image_urls']) - 1}")
    return Path(job) / "inputs" / request["image_urls"][k].rsplit("/", 1)[-1]


def camera(job, k: int) -> tuple[np.ndarray, np.ndarray, str]:
    """Frame k's camera in the published world: (OpenCV world-to-camera 3x4, K 3x3 with pixel centres at
    integers, how it was made). See the module notes."""
    job = Path(job)
    frame_path(job, k)  # range check
    request, recon = _meta(job)
    fitted = recon.get("fitted_views", list(range(len(recon["extrinsic"]))))
    if len(fitted) != len(recon["extrinsic"]):
        raise ValueError("reconstruction.json has a different number of cameras than fitted_views")
    if k in fitted:
        p = fitted.index(k)
        return np.asarray(recon["extrinsic"][p], float)[:3, :4], np.asarray(recon["intrinsic"][p], float), "fitted"
    if recon.get("up_source") != "arkit_gravity" or not request.get("extrinsics"):
        raise ValueError(f"frame {k} was held out of the fit and this world has no camera for it; pick a fitted frame")
    from gaussian_refiner import interpolate_pose_corrections  # imports torch; only held-out frames pay for it

    times = request.get("view_timestamps") or list(range(len(request["image_urls"])))
    raw = np.asarray(request["extrinsics"], float)[:, :3, :4]
    w2c = interpolate_pose_corrections([times[i] for i in fitted], raw[fitted], np.asarray(recon["extrinsic"], float),
                                       [times[k]], raw[[k]])[0]
    return w2c, np.asarray(request["intrinsics"][k], float), "held out: ARKit pose, corrected like its fitted neighbours"


def project(job, k: int, xyz) -> tuple[float, float, float]:
    """(u, v, z): pixel of an Augur point in frame k (centres at integers) and its depth along the camera's
    axis. z <= 0 means the point is behind the camera and (u, v) mean nothing."""
    w2c, kk, _ = camera(job, k)
    c = w2c[:, :3] @ _point(xyz) + w2c[:, 3]
    u, v, _ = kk @ (c / c[2]) if c[2] else (math.nan, math.nan, 1.0)
    return float(u), float(v), float(c[2])


@functools.lru_cache(maxsize=1)
def _scene_at(path: str, _stamp):
    import open3d as o3d

    mesh = o3d.io.read_triangle_mesh(path)
    if not mesh.has_triangles():
        raise ValueError(f"{path} has no triangles")
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    return scene


def cast(job, origins, directions) -> dict:
    """Open3D's cast_rays on <job>/scene-detail.ply (loaded once per process): t_hit (in units of each
    direction's length; inf = no hit), primitive_ids, primitive_uvs and primitive_normals, as numpy arrays."""
    import open3d as o3d

    path = Path(job) / "scene-detail.ply"
    scene = _scene_at(str(path), path.stat().st_mtime_ns)
    rays = np.concatenate([np.asarray(origins, np.float32).reshape(-1, 3), np.asarray(directions, np.float32).reshape(-1, 3)], axis=1)
    return {key: value.numpy() for key, value in scene.cast_rays(o3d.core.Tensor(rays)).items()}


def lidar_map(job, k: int):
    """(usable LiDAR z-depth of frame k in metres, upright, 0 = no measurement; its K), or None without depth."""
    from PIL import Image
    from collision_mesh import usable_depth

    request, _ = _meta(Path(job))
    urls, confidence = request.get("depth_urls") or [], request.get("depth_confidence_urls") or []
    if k >= min(len(urls), len(confidence)) or not urls[k] or not confidence[k]:
        return None
    local = lambda url: DATA_ROOT / url.split("://", 1)[1]
    with Image.open(local(urls[k])) as d, Image.open(local(confidence[k])) as c:
        depth = usable_depth(np.asarray(d), np.asarray(c))
    return np.ascontiguousarray(np.rot90(depth, -int(request.get("depth_turns_cw", 0)))), np.asarray(request["depth_intrinsics"][k], float)


def point_from_pixel(job, k: int, u: float, v: float) -> dict:
    """The Augur-world point seen at pixel (u, v) of frame k: the ray from its camera through that pixel, hit
    on scene-detail.ply. Where the mesh has a hole (it has some on glossy posters and ceilings that the LiDAR
    measured), the LiDAR depth at that pixel places the point on the same ray instead. Returns {"position",
    "depth_m" (along the camera's axis), "surface" (what placed it: "mesh" or "lidar"), "lidar_depth_m" (the
    LiDAR at that pixel; None where it measured nothing usable, as past 5 m), "lidar_agrees" (mesh and LiDAR
    within LIDAR_AGREE_M + LIDAR_AGREE_FRAC of the depth; None unless both exist), "normal" (of the mesh
    triangle hit), "frame", "pixel", "camera"}. When they disagree, the ray probably slipped past something
    thin the mesh lacks (a door frame edge, a chair leg) or met a floater: pick a pixel on a flat face instead."""
    job = Path(job)
    w2c, kk, how = camera(job, k)
    _, recon = _meta(job)
    height, width = recon["image_shape"]
    from PIL import Image

    with Image.open(frame_path(job, k)) as image:
        if image.size != (width, height):
            raise ValueError(f"frame {k} is {image.size[0]}x{image.size[1]} but its camera is for {width}x{height}")
    if not (-0.5 <= u <= width - 0.5 and -0.5 <= v <= height - 0.5):
        raise ValueError(f"pixel ({u}, {v}) is outside the {width}x{height} frame")
    ray = np.linalg.inv(kk) @ [u, v, 1.0]  # camera frame with z = 1, so a hit's t is its depth
    origin, direction = -w2c[:, :3].T @ w2c[:, 3], w2c[:, :3].T @ ray
    hit = cast(job, origin, direction)
    lidar, measured = lidar_map(job, k), None
    if lidar is not None:
        x, y, _ = lidar[1] @ ray  # the depth map's pixel on the same ray (same ARFrame, its own K)
        row, col = int(round(y)), int(round(x))
        if 0 <= row < lidar[0].shape[0] and 0 <= col < lidar[0].shape[1] and lidar[0][row, col] > 0:
            measured = round(float(lidar[0][row, col]), 4)
    t, surface, normal = float(hit["t_hit"][0]), "mesh", [round(float(c), 3) for c in hit["primitive_normals"][0]]
    if not math.isfinite(t):
        if measured is None:
            raise ValueError(f"frame {k} pixel ({u}, {v}): neither scene-detail.ply nor the LiDAR has a surface there; "
                             "try the same place in a frame nearer to it")
        t, surface, normal = measured, "lidar", None
    agrees = None if surface == "lidar" or measured is None else abs(t - measured) <= LIDAR_AGREE_M + LIDAR_AGREE_FRAC * measured
    return {"position": [round(float(c), 4) for c in origin + t * direction], "depth_m": round(t, 4), "surface": surface,
            "lidar_depth_m": measured, "lidar_agrees": agrees, "normal": normal, "frame": int(k), "pixel": [float(u), float(v)],
            "camera": how}


# ---- pictures -----------------------------------------------------------------------------------------
def _font(size: int):
    from PIL import ImageFont

    return ImageFont.load_default(size=size)


def contact_sheet(job, out_png, every: int = 20, size: int = 320, frames=None) -> list[int]:
    """A grid of capture frames, every `every`-th (or the indices in `frames`), each `size` px on its long side
    with its frame index printed on it ("held out": its camera is interpolated, see the module notes).
    Returns the frame indices drawn, in order."""
    from PIL import Image, ImageDraw

    job = Path(job)
    request, _ = _meta(job)
    picks = [int(k) for k in frames] if frames is not None else list(range(0, len(request["image_urls"]), max(1, int(every))))
    held = set(request.get("holdout_views") or [])
    font, tiles = _font(max(14, size // 11)), []
    for k in picks:
        with Image.open(frame_path(job, k)) as image:
            tile = image.convert("RGB")
        tile.thumbnail((size, size))
        ImageDraw.Draw(tile).text((5, 3), f"{k}" + (" held out" if k in held else ""), font=font, fill=(255, 230, 0),
                                  stroke_width=3, stroke_fill=(0, 0, 0))
        tiles.append(tile)
    if not tiles:
        raise ValueError("no frames to draw")
    gap, tw, th = 4, max(t.width for t in tiles), max(t.height for t in tiles)
    cols = max(1, math.ceil(math.sqrt(len(tiles) * th / tw)))  # a roughly square sheet
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGB", (gap + cols * (tw + gap), gap + rows * (th + gap)), (30, 30, 30))
    for i, tile in enumerate(tiles):
        sheet.paste(tile, (gap + (i % cols) * (tw + gap), gap + (i // cols) * (th + gap)))
    sheet.save(out_png)
    return picks


def frame_png(job, k: int, out_png, places=(), marks=(), step: int = 100) -> list[dict]:
    """Frame k at full size under a pixel grid (a line every `step` px, labelled with u along the top and v down
    the side) to read off the pixel of a place. `places` (names or points) are drawn where they project, and
    `marks` ((u, v, label) tuples) where given. Returns where each place landed: {"place", "u", "v", "z"}."""
    from PIL import Image, ImageDraw

    job = Path(job)
    with Image.open(frame_path(job, k)) as image:
        base = image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw, font = ImageDraw.Draw(overlay), _font(16)
    for u in range(0, base.width, step):
        draw.line([(u, 0), (u, base.height)], fill=(0, 255, 255, 110))
        draw.text((u + 2, 2), str(u), font=font, fill=(0, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    for v in range(0, base.height, step):
        draw.line([(0, v), (base.width, v)], fill=(0, 255, 255, 110))
        draw.text((2, v + 2), str(v), font=font, fill=(0, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    landed, marks = [], list(marks)
    for place in places:
        u, v, z = project(job, k, resolve(job, place))
        landed.append({"place": place if isinstance(place, str) else [float(c) for c in place], "u": round(u, 1), "v": round(v, 1), "z": round(z, 3)})
        if z > 0:
            marks.append((u, v, f"{place if isinstance(place, str) else 'point'} ({z:.2f} m)"))
    for u, v, label in marks:
        draw.ellipse([u - 12, v - 12, u + 12, v + 12], outline=(255, 40, 40, 255), width=3)
        draw.line([(u - 4, v), (u + 4, v)], fill=(255, 40, 40, 255))
        draw.line([(u, v - 4), (u, v + 4)], fill=(255, 40, 40, 255))
        draw.text((u + 15, v - 10), str(label), font=font, fill=(255, 80, 80, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    Image.alpha_composite(base, overlay).convert("RGB").save(out_png)
    return landed


def top_down(job, out_png, top_m: float = TOP_M) -> dict:
    """Map of the scan seen from above: robot_sim's heightfield for robots up to top_m (scene_grid, cached in
    <job>/robot_sim/cache), Augur x to the right and z down (looking down -Y), a 1 m grid labelled every 5 m,
    the recorded route (walk_path.json) and the places, with a legend below the map. One pixel is one grid cell
    (2.5 cm). Returns the pixel mapping, x = x0 + column / px_per_m and z = z0 + row / px_per_m, and the map's size."""
    import robot_sim as rs
    from PIL import Image, ImageDraw

    job = Path(job)
    grid = rs.scene_grid(job, job / "robot_sim", top_m)
    heights, cell = grid["heights"], rs.CELL_M
    nrow, ncol = heights.shape
    # Grid row r is MuJoCo y = y0 + r * cell = Augur -z, so z grows with the reversed rows; column c is x.
    x0, z0 = grid["x0"], -(grid["y0"] + (nrow - 1) * cell)
    rgb = np.full((nrow, ncol, 3), 255, np.uint8)  # scanned floor
    rgb[~grid["known"]] = 205  # unscanned
    tall = heights >= rs.STEP_M
    rgb[tall] = (120 - 100 * np.clip(heights[tall] / top_m, 0, 1))[:, None].astype(np.uint8)  # darker = taller
    rgb[np.isfinite(grid["ceiling"])] = (110, 160, 235)  # overhangs: desk and table tops, shelves, lintels
    image = Image.fromarray(np.ascontiguousarray(rgb[::-1]))
    draw, font, small = ImageDraw.Draw(image), _font(22), _font(15)
    px = lambda x, z: ((x - x0) / cell, (z - z0) / cell)
    for x in range(math.ceil(x0), math.floor(x0 + (ncol - 1) * cell) + 1):
        c = px(x, 0)[0]
        draw.line([(c, 0), (c, nrow)], fill=(255, 150, 150) if x % 5 else (220, 40, 40), width=1 if x % 5 else 2)
        if x % 5 == 0:
            draw.text((c + 3, 3), f"x {x}", font=font, fill=(200, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255))
    for z in range(math.ceil(z0), math.floor(z0 + (nrow - 1) * cell) + 1):
        r = px(0, z)[1]
        draw.line([(0, r), (ncol, r)], fill=(255, 150, 150) if z % 5 else (220, 40, 40), width=1 if z % 5 else 2)
        if z % 5 == 0:
            draw.text((3, r + 3), f"z {z}", font=font, fill=(200, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255))
    places = load(job)
    if (job / "walk_path.json").is_file():
        track = np.asarray(json.loads((job / "walk_path.json").read_text())["position"], float)
        draw.line([px(x, z) for x, _, z in track], fill=(255, 140, 0), width=4, joint="curve")
    for name, place in places.items():
        c, r = px(place["position"][0], place["position"][2])
        draw.ellipse([c - 8, r - 8, c + 8, r + 8], fill=(230, 0, 90), outline=(255, 255, 255), width=2)
        left = c + 11 + draw.textlength(name, font=font) > ncol  # no room on the right: label on the left
        draw.text((c - 11 - draw.textlength(name, font=font) if left else c + 11, r - 12), name, font=font, fill=(0, 0, 0),
                  stroke_width=3, stroke_fill=(255, 255, 255))
    legend = [f"{job.name}: seen from above, x right, z down, 1 m grid; one pixel = {cell * 100:.1f} cm",
              f"white floor, light grey unscanned, dark obstacles (darker = taller, up to {top_m} m), blue overhangs (desk, shelf, lintel)",
              "orange: recorded route (walk_path.json); pink: places",
              f"pixel (column c, row r) = x {x0:.3f} + c/{1 / cell:.0f}, z {z0:.3f} + r/{1 / cell:.0f}"]
    width = max(ncol, int(max(draw.textlength(line, font=small) for line in legend)) + 20)
    sheet = Image.new("RGB", (width, nrow + 24 * len(legend) + 12), (255, 255, 255))  # the legend goes below the map
    sheet.paste(image, (0, 0))
    for i, line in enumerate(legend):
        ImageDraw.Draw(sheet).text((10, nrow + 6 + 24 * i), line, font=small, fill=(0, 0, 0))
    sheet.save(out_png)
    return {"png": str(out_png), "x0": round(x0, 4), "z0": round(z0, 4), "px_per_m": round(1 / cell, 3), "size": [ncol, nrow],
            "grid": grid["provenance"].get("grid_cache"), "places": len(places)}


# ---- the simulator's surfaces ---------------------------------------------------------------------------
def surface_height(job, xyz, top_m: float = TOP_M) -> dict:
    """What an object at xyz would rest on in robot_sim's scene for robots up to top_m (scene_grid, cached): the
    highest support at (x, z) that is not above the point, out of the heightfield (the floor, or the top of
    something standing on it) and the overhang boxes (desk and table tops, shelves) whose underside is below
    the point. A point on the floor under a desk gets the floor; a point on or above the desk gets its top.
    Returns {"y": Augur y of the surface, "above_floor_m", "kind": "floor" | "obstacle" | "overhang",
    "scanned": the cell was seen or is a small capture hole, "grid"}. These are the simulator's surfaces, which
    is where an object must be set there, not the real ones: robot_sim's overhang boxes span whole 10 cm steps
    and are at least 10 cm thick (overhangs, q=0.1), so the round table on a75bd90b, whose top the mesh has at
    0.66-0.68 m, is a box topped at 0.80 m. Geometry above top_m is not in the grid either: a wall is a column
    top_m tall there. A point inside a wall or an obstacle of the grid has no surface under it: ValueError."""
    import robot_sim as rs

    job, p = Path(job), _point(xyz)
    grid = rs.scene_grid(job, job / "robot_sim", top_m)
    mx, my, mz = rs.to_mj(p, grid["floor_h"])
    row, col = int(round((my - grid["y0"]) / rs.CELL_M)), int(round((mx - grid["x0"]) / rs.CELL_M))
    heights = grid["heights"]
    if not (0 <= row < heights.shape[0] and 0 <= col < heights.shape[1]):
        raise ValueError(f"{p.tolist()} is outside the scanned scene")
    top = float(heights[row, col])
    if top > mz + SUPPORT_TOL_M:
        raise ValueError(f"{p.tolist()} is inside scene geometry ({top:.2f} m tall there, the point {mz:.2f} m above the floor)")
    kind = "obstacle" if top >= rs.STEP_M else "floor"
    b = grid["boxes"].reshape(-1, 6)
    under = (np.abs(mx - b[:, 0]) <= b[:, 3]) & (np.abs(my - b[:, 1]) <= b[:, 4]) & (b[:, 2] - b[:, 5] <= mz + SUPPORT_TOL_M)
    if under.any() and float((b[under, 2] + b[under, 5]).max()) > top:
        top, kind = float((b[under, 2] + b[under, 5]).max()), "overhang"
    return {"y": round(grid["floor_h"] + top, 4), "above_floor_m": round(top, 4), "kind": kind,
            "scanned": bool(grid["known"][row, col]), "grid": grid["provenance"].get("grid_cache")}


# ---- command line ---------------------------------------------------------------------------------------
def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="Named places in a scanned world (see the module notes).")
    parser.add_argument("job", type=Path, help="spatial job folder")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("sheet", help="contact sheet of the capture frames")
    s.add_argument("out", type=Path)
    s.add_argument("--every", type=int, default=20)
    s.add_argument("--size", type=int, default=320, help="long side of each frame, px")
    s.add_argument("--frames", help="FIRST-LAST: only this range (still every --every)")
    f = sub.add_parser("frame", help="one frame at full size under a pixel grid")
    f.add_argument("index", type=int)
    f.add_argument("out", type=Path)
    f.add_argument("--place", action="append", default=[], help="draw this place (a name or x,y,z) where it projects")
    p = sub.add_parser("pick", help="the Augur point seen at a pixel")
    p.add_argument("index", type=int)
    p.add_argument("u", type=float)
    p.add_argument("v", type=float)
    a = sub.add_parser("add", help="name a place")
    a.add_argument("name")
    where = a.add_mutually_exclusive_group(required=True)
    where.add_argument("--pixel", nargs=3, type=float, metavar=("FRAME", "U", "V"))
    where.add_argument("--xyz", nargs=3, type=float, metavar=("X", "Y", "Z"))
    a.add_argument("--by", required=True, help="who named it")
    a.add_argument("--force", action="store_true", help="store a --pixel point even where the LiDAR disagrees with the mesh")
    sub.add_parser("list", help="print the places")
    m = sub.add_parser("map", help="top-down map with the route and the places")
    m.add_argument("out", type=Path)
    m.add_argument("--top-m", type=float, default=TOP_M)
    h = sub.add_parser("surface", help="the surface under a point in robot_sim's scene")
    h.add_argument("xyz", nargs=3, type=float)
    h.add_argument("--top-m", type=float, default=TOP_M)
    args = parser.parse_args(argv)
    show = lambda value: print(json.dumps(value, indent=2))
    if args.command == "sheet":
        frames = None
        if args.frames:
            first, last = (int(v) for v in args.frames.split("-"))
            frames = range(first, last + 1, max(1, args.every))
        show({"png": str(args.out), "frames": contact_sheet(args.job, args.out, args.every, args.size, frames)})
    elif args.command == "frame":
        show({"png": str(args.out), "places": frame_png(args.job, args.index, args.out, places=args.place)})
    elif args.command == "pick":
        show(point_from_pixel(args.job, args.index, args.u, args.v))
    elif args.command == "add":
        if args.pixel:
            hit = point_from_pixel(args.job, int(args.pixel[0]), args.pixel[1], args.pixel[2])
            if hit.get("lidar_agrees") is False and not args.force:  # a door edge can hit the wall behind it in the mesh
                raise SystemExit(f"not stored: the mesh ({hit['depth_m']} m) and the LiDAR ({hit['lidar_depth_m']} m) disagree "
                                 f"at that pixel; pick another pixel, or pass --force to store the mesh point anyway")
            source = {key: hit[key] for key in ("frame", "pixel", "depth_m", "lidar_depth_m", "lidar_agrees", "normal", "camera")}
            show({"place": args.name, **add(args.job, args.name, hit["position"], source, args.by)})
        else:
            show({"place": args.name, **add(args.job, args.name, args.xyz, "xyz typed in", args.by)})
    elif args.command == "list":
        show(load(args.job))
    elif args.command == "map":
        show(top_down(args.job, args.out, args.top_m))
    else:
        show(surface_height(args.job, args.xyz, args.top_m))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # robot_sim, collision_mesh, gaussian_refiner
    main()
