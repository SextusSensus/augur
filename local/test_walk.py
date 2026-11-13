"""Self-check for local/static/walk.js, the Street-View walk graph of the splat viewer, run in node
(skipped when node is not installed): python -I local/test_walk.py"""
import json
import math
import shutil
import subprocess
from pathlib import Path

WALK = (Path(__file__).resolve().parent / "static" / "walk.js").as_uri()
EYE = 0.3  # ARKit-like world: origin at the first phone pose, +Y up, floor ~1.4 m below


def w2c(centre, yaw):
    """OpenCV world-to-camera [R|t] of a level camera at `centre` looking along yaw (0 = +X, 90° = +Z)."""
    f = [math.cos(yaw), 0.0, math.sin(yaw)]
    right = [-f[2], 0.0, f[0]]  # forward x down(0,-1,0)
    rows = [right, [0.0, -1.0, 0.0], f]
    return [r + [-sum(a * b for a, b in zip(r, centre))] for r in rows]


# An L walk sampled every 0.25 m: 6 m along +X, 4 m along +Z, then back the same way (a revisit).
out = [(x * 0.25, EYE, 0.0, 0.0) for x in range(25)] + [(6.0, EYE, z * 0.25, math.pi / 2) for z in range(1, 17)]
walk = out + [(x, y, z, yaw + math.pi) for x, y, z, yaw in reversed(out[:-1])]
cameras = [w2c([x + 0.01 * math.sin(i), y + 0.02 * math.cos(i), z], yaw) for i, (x, y, z, yaw) in enumerate(walk)]  # hand shake

script = f"""
import * as W from {json.dumps(WALK)};
const scene = {{ extrinsic: {json.dumps(cameras)} }};
const track = W.trackOf(scene);
const {{ nodes, sequence }} = W.waypoints(track);
const at = (x, z) => W.nearest(nodes, [x, {EYE}, z]);
const out = {{
  count: nodes.length, sequence,
  positions: nodes.map((n) => n.position), looks: nodes.map((n) => n.look), neighbours: nodes.map((n) => n.neighbours),
  forward: W.step(nodes, at(2, 0), [1, 0, 0]), back: W.step(nodes, at(2, 0), [-1, 0, 0]), side: W.step(nodes, at(2, 0), [0, 0, 1]),
  corner: W.step(nodes, at(6, 0), [0, 0, 1]),
  route: W.route(nodes, at(0, 0), at(6, 4)),
  floorClick: W.pick(nodes, at(0, 0), [Math.cos(Math.atan(1.4 / 3)), -Math.sin(Math.atan(1.4 / 3)), 0]),  // floor 3 m ahead
  upClick: W.pick(nodes, at(0, 0), [0.9, 0.3, 0]), behind: W.pick(nodes, at(0, 0), [-1, -0.5, 0]),
  path: W.waypoints(W.trackOf({{ walk_path: {{ position: [[0, 1, 0], [0.5, 1, 0], [1.5, 1, 0], [2.6, 1, 0], [null, 1, 0]],
                                              t: [0, 0.5, 1.5, 2.6, 3] }} }})).nodes.map((n) => n.position),
  // augur.walk_path.v1: quaternion [x, y, z, w] camera-to-world, three.js camera (looks down -Z).
  timed: W.trackOf({{ walk_path: {{ position: [[0, 1, 0], [1, 1, 0]], t: [5, 6], hfov: [60, 50],
                                   quaternion: [[0, 0, 0, 1], [0, Math.SQRT1_2, 0, Math.SQRT1_2]] }} }}),
  garbage: W.trackOf({{ extrinsic: [[0]] }}), none: W.trackOf({{}}),
}};
console.log(JSON.stringify(out));
"""

if not shutil.which("node"):
    print("test_walk: skipped (node not installed)")
    raise SystemExit(0)
r = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout)
pos, nb = r["positions"], r["neighbours"]
near = lambda x, z: min(range(len(pos)), key=lambda i: math.hypot(pos[i][0] - x, pos[i][2] - z))

# ~1 m apart along 10 m of walk; the way back reuses the way out's nodes (one place, one node).
assert 10 <= r["count"] <= 12, r["count"]
assert all(abs(p[1] - EYE) < 0.03 for p in pos), [p[1] for p in pos]  # eye height, shake smoothed
for i, links in enumerate(nb):
    assert links and all(i in nb[j] for j in links) and i not in links, (i, links)  # symmetric, no self-links
    for j in links:
        d = math.dist(pos[i], pos[j])
        assert 0.6 < d < 1.6, (i, j, d)  # edges are walking steps
assert len(r["sequence"]) > r["count"] and r["sequence"][0] == r["sequence"][-1] == near(0, 0), r["sequence"]  # back to the start
# Default look: where the cameras looked (level unit vectors); on the way out the first leg looks +X.
assert all(abs(math.hypot(l[0], l[2]) - 1) < 1e-6 and l[1] == 0 for l in r["looks"])
assert r["looks"][near(3, 0)][0] > 0.9, r["looks"][near(3, 0)]
# Steps, routes and clicks only follow edges.
assert pos[r["forward"]][0] > 2.5 and pos[r["back"]][0] < 1.5 and r["side"] == -1, (r["forward"], r["back"], r["side"])
assert pos[r["corner"]][2] > 0.5, pos[r["corner"]]
assert r["route"][0] == near(0, 0) and r["route"][-1] == near(6, 4) and 9 <= len(r["route"]) <= 12, r["route"]
assert abs(pos[r["floorClick"]][0] - 3) < 0.6 and abs(pos[r["floorClick"]][2]) < 0.1, pos[r["floorClick"]]
assert abs(pos[r["upClick"]][0] - 1) < 0.6, pos[r["upClick"]]  # above the horizon: the next node that way
assert r["behind"] == -1  # nothing behind the start
# walk_path.json: its own positions (no smoothing), bad rows dropped, t / quaternion / hfov kept.
assert r["path"] == [[0, 1, 0], [1.5, 1, 0], [2.6, 1, 0]], r["path"]
timed = r["timed"]
assert timed["times"] == [5, 6] and timed["hfov"] == [60, 50] and r["garbage"] is None and r["none"] is None, timed
assert all(abs(a - b) < 1e-9 for a, b in zip(timed["looks"][0] + timed["looks"][1], [0, 0, -1, -1, 0, 0])), timed["looks"]  # yaw +90°: -Z turns to -X
print("test_walk: ok", json.dumps({"nodes": r["count"], "route": len(r["route"])}))
