// Street-View walk graph for the splat viewer (viewer.js). Pure math, no three.js: local/test_walk.py runs it in node.
// Frame: the job's world as published (metres, +Y up, gravity-levelled; reconstruction.json "up").
// Nodes sit on the capture track (where the phone was, so free space at eye height), one per ~1 m walked;
// a node within MERGE_M of an earlier one (the walk came back) is reused, which links the two passes.
// Moving is only ever along these edges, so a walk never crosses a wall the capture did not cross.

const MERGE_M = 0.6;  // ponytail: two passes this close are one place; a thin wall walked on both sides closer than this would join them
const EYE_DROP_M = 1.4;  // ponytail: phone height above the floor while scanning; only aims floor clicks and floor marks
const flat = ([x, , z]) => { const n = Math.hypot(x, z); return n > 1e-9 ? [x / n, 0, z / n] : null; };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const across = (a, b) => Math.hypot(a[0] - b[0], a[2] - b[2]);  // horizontal distance
const finite = (v, n) => Array.isArray(v) && v.length === n && v.every(Number.isFinite);

/** Camera-to-world quaternion [x, y, z, w] (three.js camera: looks down -Z) -> its look direction. */
const forwardOf = ([x, y, z, w]) => [-2 * (x * z + w * y), -2 * (y * z - w * x), -(1 - 2 * (x * x + y * y))];

/** The walk to build nodes from: walk_path.json (worker.py docstring, schema augur.walk_path.v1: t [s],
 * position [[x,y,z]], quaternion [[x,y,z,w]] camera-to-world in three.js axes, hfov [deg]) when the job has
 * one, else the fitted cameras (reconstruction.json "extrinsic", OpenCV world-to-camera, capture order):
 * centre -Rᵀt, look = R's third row (+Z forward), positions box-smoothed over `window` cameras (hand shake).
 * Returns { positions, looks (or null), times (or null), hfov (or null) }, or null when there is no usable track. */
export function trackOf(scene = {}, window = 9) {
  const path = scene.walk_path;
  if (path && Array.isArray(path.position)) {
    const keep = path.position.map((p, i) => finite(p, 3) ? i : -1).filter((i) => i >= 0);
    const column = (name, ok) => Array.isArray(path[name]) && path[name].length === path.position.length
      && keep.every((i) => ok(path[name][i])) ? keep.map((i) => path[name][i]) : null;
    const quaternions = column("quaternion", (q) => finite(q, 4));
    return keep.length > 1 ? { positions: keep.map((i) => path.position[i]), looks: quaternions && quaternions.map(forwardOf),
      times: column("t", Number.isFinite), hfov: column("hfov", Number.isFinite) } : null;
  }
  const cams = (Array.isArray(scene.extrinsic) ? scene.extrinsic : []).filter((m) => Array.isArray(m) && m.length >= 3
    && m.slice(0, 3).every((row) => finite(row.slice(0, 4), 4)));
  if (cams.length < 2) return null;
  const raw = cams.map((m) => [0, 1, 2].map((j) => -(m[0][j] * m[0][3] + m[1][j] * m[1][3] + m[2][j] * m[2][3])));
  const half = Math.floor(window / 2);
  const positions = raw.map((_, i) => {
    const k = Math.min(half, i, raw.length - 1 - i);  // symmetric, so the ends are not pulled inward
    const part = raw.slice(i - k, i + k + 1);
    return [0, 1, 2].map((j) => part.reduce((s, p) => s + p[j], 0) / part.length);
  });
  return { positions, looks: cams.map((m) => m[2].slice(0, 3)), times: null };
}

/** Nodes every `spacing` metres walked along the track: [{ position, look (unit, level), neighbours }], plus
 * `sequence`, the node indices in walk order (what "play walk" follows without a walk_path.json). */
export function waypoints(track, spacing = 1) {
  const nodes = [], sequence = [];
  let last = -1, walked = 0, lookSum = [0, 0, 0];
  const visit = (i) => {
    const p = track.positions[i];
    let at = nodes.findIndex((node) => across(node.position, p) < MERGE_M && Math.abs(node.position[1] - p[1]) < 0.5);
    if (at < 0) {
      const travel = last >= 0 ? sub(p, nodes[last].position) : sub(track.positions[Math.min(i + 1, track.positions.length - 1)], p);
      nodes.push({ position: p.slice(), look: flat(lookSum) || flat(travel) || [0, 0, -1], neighbours: [] });
      at = nodes.length - 1;
    }
    if (last >= 0 && at !== last && !nodes[at].neighbours.includes(last)) {
      nodes[at].neighbours.push(last);
      nodes[last].neighbours.push(at);
    }
    if (at !== last) sequence.push(at);
    last = at;
    lookSum = [0, 0, 0];
  };
  track.positions.forEach((p, i) => {
    const look = track.looks && flat(track.looks[i]);
    if (look) lookSum = lookSum.map((v, j) => v + look[j]);
    if (i === 0) return visit(0);
    walked += across(p, track.positions[i - 1]);
    if (walked >= spacing) { walked %= spacing; visit(i); }  // the remainder carries: ~1 node per `spacing` walked
    else if (i === track.positions.length - 1 && walked >= spacing / 2) visit(i);
  });
  return { nodes, sequence };
}

/** Shortest node path from → to along the edges (Dijkstra; a few hundred nodes), [] when unreachable. */
export function route(nodes, from, to) {
  const dist = nodes.map(() => Infinity), prev = nodes.map(() => -1), done = nodes.map(() => false);
  dist[from] = 0;
  for (;;) {
    let u = -1;
    for (let i = 0; i < nodes.length; i++) if (!done[i] && dist[i] < Infinity && (u < 0 || dist[i] < dist[u])) u = i;
    if (u < 0) return [];
    if (u === to) break;
    done[u] = true;
    for (const v of nodes[u].neighbours) {
      const d = dist[u] + Math.hypot(...sub(nodes[v].position, nodes[u].position));
      if (d < dist[v]) { dist[v] = d; prev[v] = u; }
    }
  }
  const path = [to];
  while (path[0] !== from) path.unshift(prev[path[0]]);
  return path;
}

/** The neighbour of `from` most in `heading`'s direction (horizontal, within 70°), -1 if none. */
export function step(nodes, from, heading) {
  const want = flat(heading);
  let best = -1, bestCos = Math.cos(70 * Math.PI / 180);
  for (const n of want ? nodes[from].neighbours : []) {
    const dir = flat(sub(nodes[n].position, nodes[from].position));
    const cos = dir ? dir[0] * want[0] + dir[2] * want[2] : -1;
    if (cos > bestCos) { best = n; bestCos = cos; }
  }
  return best;
}

/** Where a click along `ray` (unit, world) from the node `from` goes: below the horizon it is taken to hit
 * the floor EYE_DROP_M below the eye, and the reachable node within 30° of that bearing closest to the hit
 * wins; above it, the nearest such node. -1 when nothing lies that way. */
export function pick(nodes, from, ray) {
  const bearing = flat(ray);
  if (!bearing) return -1;
  const down = -ray[1] / Math.hypot(ray[0], ray[2]);
  const want = down > 0.02 ? Math.min(Math.max(EYE_DROP_M / down, 0.5), 15) : 0;
  const reach = new Set(component(nodes, from));
  let best = -1, bestScore = Infinity;
  nodes.forEach((node, i) => {
    if (i === from || !reach.has(i)) return;
    const offset = sub(node.position, nodes[from].position), d = Math.hypot(offset[0], offset[2]);
    const dir = flat(offset);
    if (!dir || d > 15) return;
    const angle = Math.acos(Math.min(1, dir[0] * bearing[0] + dir[2] * bearing[2]));
    if (angle > Math.PI / 6) return;
    const score = Math.abs(d - want) + 2 * angle;  // ~2 m of distance mismatch per radian off the bearing
    if (score < bestScore) { best = i; bestScore = score; }
  });
  return best;
}

function component(nodes, from) {
  const seen = [from];
  for (let k = 0; k < seen.length; k++) for (const n of nodes[seen[k]].neighbours) if (!seen.includes(n)) seen.push(n);
  return seen;
}

/** The node nearest to `point` (3D), -1 for no nodes. */
export function nearest(nodes, point) {
  let best = -1, bestD = Infinity;
  nodes.forEach((node, i) => { const d = Math.hypot(...sub(node.position, point)); if (d < bestD) { best = i; bestD = d; } });
  return best;
}

export { EYE_DROP_M };
