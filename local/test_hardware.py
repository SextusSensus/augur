"""Self-check for spatial/service/hardware.py (stdlib only, no GPU): python -I local/test_hardware.py"""
import ast
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spatial" / "service"))
import hardware as hw  # noqa: E402

for name in [n for n in os.environ if n.startswith(("AUGUR_SIM_", "SPATIAL_"))]:
    os.environ.pop(name)
CARD = 8151 / 1024  # RTX 5060 Laptop as torch and nvidia-smi report it (7.96 GiB)

# /proc/meminfo parsing; a simulated total keeps what is in use and shrinks what is left.
with tempfile.TemporaryDirectory() as tmp:
    fake = Path(tmp) / "meminfo"
    fake.write_text("MemTotal:       12247236 kB\nMemFree:          207932 kB\nMemAvailable:    6241304 kB\nHugePages_Total:       0\n")
    total, available, source = hw.ram_gb(None, str(fake))
    assert source in ("meminfo", "cgroup") and abs(total - 11.68) < 0.01 and abs(available - 5.95) < 0.01, (total, available)
    total, available, source = hw.ram_gb({"sim_ram_gb": 6}, str(fake))
    assert source == "sim" and total == 6 and abs(available - (5.95 - 5.68)) < 0.01, (total, available)
    assert hw.ram_gb({"sim_ram_gb": 64}, str(fake))[0] < 12  # a simulation never adds RAM
    assert hw.ram_gb(None, str(Path(tmp) / "missing"))[2] == "assumed"

# Today's box gives today's limits (the constants this module replaced).
today = hw.limits({"vram_gb": CARD, "ram_gb": 11.68, "cpu_threads": 16})
assert today["gaussian_cap"] == int((CARD - 2) * 975_000) == 5_810_961, today  # measured ~1 KB/Gaussian (2026-11-09)
assert (today["fit_max_side"], today["eval_max_side"], today["fit_frames_cap"]) == (1280, 960, 1000), today
assert (today["lidar_max_points"], today["lidar_voxel_m"]) == (2_000_000, 0.02), today
assert (today["gpu_slots"], today["import_workers"], today["low_vram"]) == (2, 1, True), today
assert hw.limits({}) == hw.limits(hw.TODAY) and hw.limits({})["fit_frames_cap"] == 1000  # unmeasured: today's box
assert hw.limits({"vram_gb": 80})["gaussian_cap"] is None  # cloud cards keep "unlimited"
assert hw.gaussian_cap(7.93) == int((7.93 - 2) * 975_000)

# Monotonic: more VRAM or RAM never lowers a limit (the seed voxel only gets finer); a bigger fit side
# trades frames for pixels only while 1000 frames still fit, and the fitted-pixel budget only grows.
vrams, rams = (4, 6, CARD, 10, 11.99, 15.93, 20, 23.99, 31), (4, 6, 8, 11.68, 15.6, 24, 31.3, 48, 62.5, 128)
grid = {(v, r): hw.limits({"vram_gb": v, "ram_gb": r, "cpu_threads": 16}) for v in vrams for r in rams}
for (v, r), lim in grid.items():
    for key in ("gaussian_cap", "lidar_max_points", "fit_max_side"):
        lower = [grid[(w, r)][key] for w in vrams if w < v]
        assert all(x <= lim[key] for x in lower), (key, v, r)
    for key in ("lidar_max_points", "fit_max_side", "gpu_slots", "import_workers", "ram_scale"):
        assert all(grid[(v, s)][key] <= lim[key] for s in rams if s < r), (key, v, r)
    pixels = lim["fit_frames_cap"] * lim["fit_max_side"] ** 2
    assert all(grid[(v, s)]["fit_frames_cap"] * grid[(v, s)]["fit_max_side"] ** 2 <= pixels * 1.01 for s in rams if s < r), (v, r)
    assert all(grid[(w, s)]["lidar_voxel_m"] >= lim["lidar_voxel_m"] for w in vrams for s in rams if w <= v and s <= r)
    assert r < 11 or lim["fit_frames_cap"] >= 1000, (v, r, lim)  # never fewer frames than today
    assert lim["lidar_max_points"] <= 0.7 * lim["gaussian_cap"] + 1 and lim["lidar_max_points"] <= 5_000_000
# The docstring's table rows (spot checks).
assert grid[(15.93, 31.3)]["fit_max_side"] == 1280 and grid[(15.93, 31.3)]["fit_frames_cap"] == 2500
assert grid[(15.93, 11.68)]["fit_max_side"] == 1280 and grid[(23.99, 62.5)]["fit_max_side"] == 1440

# SIM: env for every job, a request field for one job; never above the real card.
saved = dict(os.environ)
try:
    os.environ["AUGUR_SIM_VRAM_GB"] = "6"
    p = hw.profile(None, CARD)
    assert (p["vram_gb"], p["vram_source"], p["gpu_total_gb"]) == (6.0, "sim", CARD) and p["simulated"] == {"sim_vram_gb": 6.0}
    del os.environ["AUGUR_SIM_VRAM_GB"]
    p = hw.profile({"sim_vram_gb": 6, "sim_ram_gb": 6}, CARD)
    small = hw.limits(p)
    assert p["vram_source"] == "sim" and p["ram_gb"] <= 6 and small["gaussian_cap"] == 3_900_000, (p, small)
    assert small["lidar_max_points"] < today["lidar_max_points"] and small["lidar_voxel_m"] > today["lidar_voxel_m"]
    assert small["fit_frames_cap"] < today["fit_frames_cap"] and small["gpu_slots"] == 1
    assert hw.profile({"sim_vram_gb": 16}, CARD)["vram_source"] == "torch"  # a bigger card cannot be simulated
    os.environ["SPATIAL_VRAM_GB"] = "7.5"
    assert hw.profile(None, CARD)["vram_gb"] == 7.5 and hw.profile({"sim_vram_gb": 6}, CARD)["vram_gb"] == 6
finally:
    os.environ.clear()
    os.environ.update(saved)

# Overrides win: worker.fit_budget and lidar_limit as written in worker.py, with this module.
source = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name in ("option", "fit_budget", "lidar_limit")]
worker = {"os": os, "hardware": hw, "hardware_used": {}, "hardware_profile": {"vram_gb": CARD, "ram_gb": 11.68}}
exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + nodes, []), "worker.py", "exec"), worker)
fit_budget, lidar_limit = worker["fit_budget"], worker["lidar_limit"]
assert fit_budget({"gaussian_render_max_side": 960}, True, CARD) == (960, 5_810_961)  # today's default
assert worker["hardware_used"] == {"fit_max_side": 960, "gaussian_cap": 5_810_961}
assert fit_budget({"gaussian_render_max_side": 960, "gaussian_budget": 1_500_000}, True, CARD)[1] == 1_500_000
assert fit_budget({"gaussian_render_max_side": 960, "bytes_per_gaussian": 1000}, True, CARD)[1] == int((CARD - 2) * 2**30 / 1350)
# A measured (allocated) 798 B/Gaussian (9b7cbe74) must leave the 1.29x reserved peak inside the card less the reserve.
measured = hw.gaussian_cap(7.96, 798)
assert measured * 798 * 1.29 < (7.96 - hw.RESERVE_GB) * 2**30 < int((7.96 - 2) * 2**30 / (1.1 * 798)) * 798 * 1.29, measured
assert fit_budget({"gaussian_render_max_side": 1280}, False, 80.0) == (1280, None)
assert lidar_limit({"max_points": 2_000_000}) == 2_000_000 and lidar_limit({"max_points": 500_000}) == 500_000
worker["hardware_profile"].update(vram_gb=4.0)  # a simulated 4 GB card: fewer seeds than the request's 2M
assert lidar_limit({"max_points": 2_000_000}) == int(0.7 * int(2.0 * 975_000)), lidar_limit({"max_points": 2_000_000})
os.environ["SPATIAL_REFINE_MAX_GAUSSIANS"] = "1000000"
try:
    assert fit_budget({"gaussian_render_max_side": 960}, True, CARD)[1] == 1_000_000
finally:
    del os.environ["SPATIAL_REFINE_MAX_GAUSSIANS"]

# Timeout: never under the old 3600 s, grows with frames x steps (a 1000-frame scan gets ~85 min).
small_job = {"image_urls": ["x"] * 24, "optimization_steps": 3000}
big = {"image_urls": ["x"] * 1000, "optimization_steps": 20000, "holdout_views": list(range(100)), "gaussian_render_max_side": 960}
assert hw.spatial_timeout_s(small_job, today) == 3600
assert 3600 < hw.spatial_timeout_s(big, today) < hw.spatial_timeout_s({**big, "optimization_steps": 40000}, today)
assert hw.spatial_timeout_s(big, today) < hw.spatial_timeout_s({**big, "gaussian_render_max_side": 1280}, today)

# report(): profile, limits, what the job overrode and ran with.
rep = hw.report(hw.profile({"sim_vram_gb": 6}, CARD), {"gaussian_budget": 1, "sim_vram_gb": 6, "image_urls": []}, {"gaussian_cap": 1})
assert rep["overrides"] == {"gaussian_budget": 1, "sim_vram_gb": 6} and rep["used"] == {"gaussian_cap": 1}
assert rep["limits"]["gaussian_cap"] == 3_900_000 and rep["planned_timeout_s"] == 3600 and rep["profile"]["vram_source"] == "sim"

# capture_import's frame cap and LiDAR seeds come from this box's profile.
os.environ["LOCAL_STORAGE_ROOT"] = tempfile.mkdtemp()
sys.path.insert(0, str(HERE))
import capture_import  # noqa: E402

assert capture_import.MAX_FIT_FRAMES == hw.limits(hw.profile())["fit_frames_cap"] == capture_import.LIMITS["fit_frames_cap"]
assert capture_import.LIDAR_MAX_POINTS == capture_import.LIMITS["lidar_max_points"]
# Named profiles apply only when a job names one, and the job's own fields win.
os.environ.pop("AUGUR_PROFILE", None)
plain = {"geometry": "lidar", "optimization_steps": 600}
assert hw.apply_profile(plain) is plain
rental = hw.apply_profile({**plain, "profile": "rental", "da3_far_views": 48})
assert rental["gaussian_budget"] == 12_000_000 and rental["da3_model"] == "depth-anything/DA3-BASE", rental
assert rental["da3_far_views"] == 48 and "sim_vram_gb" not in rental, rental  # the request wins; the whole card is used
os.environ["AUGUR_PROFILE"] = "rental"
assert hw.apply_profile(plain)["profile"] == "rental"
os.environ.pop("AUGUR_PROFILE")
try:
    hw.apply_profile({"profile": "nope"})
    raise AssertionError("unknown profile accepted")
except ValueError:
    pass
print("hardware self-check passed:", {k: today[k] for k in ("gaussian_cap", "fit_max_side", "fit_frames_cap", "lidar_max_points")})
