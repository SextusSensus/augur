// Workers: a Mentra glasses recording on its own path, no room and no phone scan. The worker_twin job
// (local/worker_twin.py) lifts the wearer's 2D hand joints into 3D and solves the arms; this page lists the
// glasses recordings, starts the job and plays the twin back beside the photo it came from.
import { api, fetchBlob, locked, postJob } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, failure, h, header, length, paint, skeleton, status, syntheticTag } from "../ui.js";

const SIDES = { left: "#d99668", right: "#7ea5c4" };  // copper, point-cloud blue
// worker_twin.json frame.joint_order: wrist, thumb CMC-MP-IP-tip, index MCP-PIP-DIP-tip, middle, ring, little.
const BONES = [[0, 1], [1, 2], [2, 3], [3, 4], [0, 5], [5, 6], [6, 7], [7, 8], [0, 9], [9, 10], [10, 11], [11, 12],
  [0, 13], [13, 14], [14, 15], [15, 16], [0, 17], [17, 18], [18, 19], [19, 20], [5, 9], [9, 13], [13, 17]];
const pct = (x) => x == null ? "?" : `${Math.round(100 * x)}%`;

export function workers(root) {
  const list = h("div", { class: "list" });
  root.append(header("Workers", "A glasses recording becomes a 3D twin of the worker: head, arms and hands moving over time, in the worker's own frame. No room or phone scan needed."),
    h("div", { class: "cols" }, h("section", { class: "block" }, h("h2", {}, "Glasses recordings"), list),
      h("section", { class: "panel" }, h("h2", {}, "What is measured"),
        h("div", { class: "limits", style: "margin-top:8px" },
          h("p", {}, "Measured: the 2D hand joints in each photo, their confidence, the photos and their order in time."),
          h("p", {}, "Estimated: wrist depth and palm direction (one camera and an average adult palm: a few cm off, more for an unusually big or small hand), the finger joints in 3D, the elbows (arm IK) and the head's tilt (from vertical lines in the photos)."),
          h("p", {}, "Assumed: the posture (the neck bends first, then the trunk leans at the hips) with the trunk turned with the head, a level head where no photo shows which way is down, and body proportions from the height you give. A hand that could not be fitted is left out, never filled in.")))));

  function row(c, twins) {
    const latest = twins[0], ready = twins.find((j) => j.state === "complete");
    const height = h("input", { type: "number", min: 1.2, max: 2.2, step: 0.01, value: "1.70", id: `wh-${c.capture_id}`, style: "width:96px" });
    const out = status();
    const go = h("button", { type: "button", class: ready ? null : "primary", onclick: async () => {
      const m = Number(height.value);
      if (!(m >= 1.2 && m <= 2.2)) { out.textContent = "Height: 1.2 to 2.2 m."; height.focus(); return; }
      go.disabled = true;
      try {
        const job = await postJob("worker_twin", { capture_id: c.capture_id, height_m: m });
        out.replaceChildren("Queued. It takes seconds on the CPU once the jobs ahead of it finish. ", h("a", { href: `#/runs/${job.job_id}` }, "Follow it"));
        live.refresh();
      } catch (e) { out.textContent = e.status === 404 ? "Worker twins need the server update: one restart turns them on." : `Couldn't start: ${e.message}`; }
      finally { go.disabled = false; }
    } }, ready ? "Make again" : "Make worker twin");
    const s = ready?.status?.summary;
    const gap = s && Math.max(s.longest_gap?.left?.s || 0, s.longest_gap?.right?.s || 0);
    const state = !latest ? chip("uploaded", "off") : latest.state === "complete" ? chip("twin ready", "ok")
      : latest.state === "error" ? chip("failed", "bad") : latest.state === "cancelled" ? chip("cancelled", "off")
      : chip(latest.state === "queued" ? "waiting in line" : `processing, ${live.progressOf(latest)}%`, "run");
    return h("div", { class: "item plain", style: "align-items:start" },
      h("div", { class: "item-main" },
        h("div", { class: "item-title" }, live.recordingName(c), state, live.isSyntheticCapture(c) && syntheticTag()),
        h("div", { class: "item-meta" }, h("span", {}, length(c.summary?.duration_s)), c.summary?.device && h("span", {}, c.summary.device), h("span", {}, ago(c.uploaded_at))),
        s && h("div", { class: "item-meta" }, h("span", {}, `${s.samples} hand samples`), h("span", {}, `left hand placed in ${pct(s.left_share)}`),
          h("span", {}, `right in ${pct(s.right_share)}`), h("span", {}, `longest gap ${gap.toFixed(1)} s`)),
        latest?.state === "error" && h("p", { class: "note bad" }, latest.status?.message || "The job failed; see its run page."),
        h("div", { class: "row", style: "margin-top:6px" }, h("label", { for: height.id, style: "margin:0" }, "Wearer's height (m)"), height, go,
          ready && h("a", { class: "button primary", href: `#/workers/${ready.job_id}` }, "Open twin")),
        out));
  }

  function update(store) {
    if (locked()) return paint(list, [["locked", () => empty("Enter the access key (bottom left) first.")]]);
    if (store.capturesError && !store.captures) return paint(list, [["err", () => failure(`Couldn't load recordings: ${store.capturesError}`, live.refreshCaptures)]]);
    if (!store.captures || !store.jobs) return paint(list, [["load", () => skeleton(3)]]);
    const glasses = store.captures.filter((c) => live.deviceOf(c.summary) === "Mentra");
    if (!glasses.length) return paint(list, [["e", () => empty("No glasses recordings yet. Upload a mentra-glasses zip under Recordings.", h("a", { class: "button", href: "#/recordings" }, "Go to recordings"))]]);
    const twins = store.jobs.filter((j) => j.kind === "worker_twin").sort((a, b) => (b.submitted_at || 0) - (a.submitted_at || 0));
    paint(list, glasses.map((c) => {
      const mine = twins.filter((j) => (j.status?.capture_id || live.requestOf(j).capture_id) === c.capture_id);
      return [JSON.stringify([c.capture_id, mine.map((j) => [j.job_id, j.state, live.progressOf(j)])]), () => row(c, mine)];
    }));
  }
  return { update };
}

/** #/workers/<job id>: one twin, its viewer filling the page (and the screen, with Full screen). */
export function workerTwin(root, jobId) {
  let viewer = null, gone = false;
  const body = h("div", {});
  root.append(h("a", { class: "back", href: "#/workers" }, "← Workers"),
    header("Worker twin", "The wearer's head, arms and hands over time, with the glasses photo of each moment. Drag to orbit. Space plays, the arrow keys step one hand sample, F goes full screen."),
    body);
  const title = root.querySelector("h1");
  async function load() {
    body.replaceChildren(skeleton(2));
    try {
      const twin = await (await api(`/files/worker-twins/${jobId}/worker_twin.json`)).json();
      const made = await twinView(twin, jobId);
      if (gone) return made.dispose();
      viewer = made;
      body.replaceChildren(viewer.node);
    } catch (e) {
      if (gone) return;
      body.replaceChildren(failure(e.status === 404 ? "This job has no twin file: it may still be running, or it failed." : `Couldn't load the twin: ${e.message}`, load),
        h("p", { class: "note" }, h("a", { href: `#/runs/${jobId}` }, "The job's run page")));
    }
  }
  load();
  function update() {
    const job = live.job(jobId), c = job && live.capture(job.status?.capture_id || live.requestOf(job).capture_id);
    const text = c ? `Worker twin: ${live.recordingName(c)}` : "Worker twin";
    if (title.textContent !== text) title.textContent = text;
  }
  return { update, dispose: () => { gone = true; viewer?.dispose(); } };
}

// The viewer's layout: the 3D view fills the box; the moment line, the photo and the controls float over it.
const CSS = `
.twin-box{position:relative;height:max(420px,calc(100vh - 270px));margin-top:12px;
  background:#0c0d0e;border:1px solid var(--line);border-radius:var(--r-lg);overflow:hidden;outline:none}
.twin-stage{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
.twin-box:focus-visible{border-color:var(--copper)}
.twin-box:fullscreen{height:100vh;border:0;border-radius:0}
.twin-box.twin-max{position:fixed;inset:0;z-index:50;height:auto;margin:0;border:0;border-radius:0}
.twin-now{position:absolute;top:12px;left:12px;max-width:min(50%,560px);margin:0;padding:6px 10px;border-radius:8px;
  background:rgba(12,13,14,.82);font-size:13px;line-height:1.45}
.twin-inset{position:absolute;top:12px;right:12px;width:min(32%,440px);min-width:180px;padding:6px;border-radius:10px;background:rgba(12,13,14,.82)}
.twin-inset .hint{margin:4px 2px 0;font-size:12px}
.twin-bar{position:absolute;left:12px;right:12px;bottom:12px;padding:8px 10px;border-radius:10px;background:rgba(12,13,14,.86)}
.twin-bar .row{gap:6px}
@media (max-width:760px){.twin-box{height:auto}.twin-box.twin-max,.twin-box:fullscreen{overflow:auto}
  .twin-stage{position:relative;height:56vh}
  .twin-now,.twin-inset,.twin-bar{position:static;width:auto;min-width:0;max-width:none;margin:8px}}
`;

/** Rotate v by the unit quaternion q = [x, y, z, w]. */
function qrot([x, y, z, w], [a, b, c]) {
  const tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a);
  return [a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx];
}

/** The twin: a 3D figure on a timeline (third or first person) with the glasses photo and its 2D joints inset. */
async function twinView(twin, jobId) {
  if (!document.getElementById("twin-css")) document.head.append(h("style", { id: "twin-css" }, CSS));
  const THREE = await import("three");
  const { OrbitControls } = await import("three/addons/controls/OrbitControls.js");
  const samples = twin.samples || [], end = samples.at(-1)?.t || 0;
  const [W, H] = twin.lens.image_size, K = twin.lens.k;
  // Worker frame (REP-103: +X forward, +Y left, +Z up, metres) to three.js (+Y up, -Z forward): the one conversion.
  const v3 = (p) => new THREE.Vector3(-p[1], p[2], -p[0]);
  const W2T = new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 0, -1), new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, 1, 0));
  const CV2GL = new THREE.Matrix4().makeScale(1, -1, -1);  // OpenCV camera axes (+Y down, +Z forward) to three's camera axes

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  Object.assign(renderer.domElement.style, { position: "absolute", inset: "0", width: "100%", height: "100%" });
  const scene = new THREE.Scene();
  const third = new THREE.PerspectiveCamera(50, W / H, 0.01, 50);
  third.position.set(-1.3, 1.55, -1.5);  // in front, off the worker's left shoulder (three.js axes)
  const first = new THREE.PerspectiveCamera(THREE.MathUtils.radToDeg(2 * Math.atan(H / 2 / K[1][1])), W / H, 0.01, 50);
  const controls = new OrbitControls(third, renderer.domElement);
  controls.target.set(0, 1.05, -0.2);
  controls.update();
  const grid = new THREE.GridHelper(4, 40, 0x4a4744, 0x23262a);  // the floor, for scale
  scene.add(grid);

  // The figure. Solid: what the data places: robot arms ending in T2-style claws (the claw each hand drives, from its
  // thumb and index tips), or with Hands, the hands themselves. Pale: what is assumed: the body from the height given
  // (standing; the trunk leans about the hips when the head looks down further than the neck bends), the head's position.
  scene.add(new THREE.HemisphereLight(0xf2efe9, 0x2b2a2c, 1.25));
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(-1.2, 3, 1.8);
  const fill = new THREE.DirectionalLight(0xffffff, 0.7);  // from the front, so the face side is not black
  fill.position.set(-2, 1.5, -2.5);
  scene.add(sun, fill);
  const clay = (color, opacity = 1, emissive = 0x000000) => new THREE.MeshStandardMaterial({ color, emissive, roughness: 0.8,
    metalness: 0, transparent: opacity < 1, opacity, depthWrite: opacity >= 1 });
  const metal = (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.6 });
  const SKIN = 0xd9b59b, assumed = clay(0xe3ddd5, 0.42, 0x2c2a27), skin = clay(SKIN), dark = clay(0x18191b);
  const steel = metal(0xa3a9b1), servo = metal(0x3b3f45), clawGhost = clay(0x9aa0a8, 0.35);
  const UP = new THREE.Vector3(0, 1, 0);
  const tube = (r1, r2, material) => new THREE.Mesh(new THREE.CylinderGeometry(r2, r1, 1, 16), material);  // r1 at its start
  const ball = (r, material) => new THREE.Mesh(new THREE.SphereGeometry(r, 20, 14), material);
  const slab = (x, y, z, material) => Object.assign(new THREE.Mesh(new THREE.BoxGeometry(x, y, z), material), { userData: { material } });
  function span(mesh, a, b) {  // stretch a unit tube from a to b
    const d = b.clone().sub(a), len = d.length();
    mesh.visible = len > 1e-4;
    if (!mesh.visible) return;
    mesh.position.copy(a).addScaledVector(d, 0.5);
    mesh.scale.set(1, len, 1);
    mesh.quaternion.setFromUnitVectors(UP, d.divideScalar(len));
  }
  // Standing body, Drillis & Contini proportions as in worker_twin.py: hips 0.53 H, knees 0.285 H, ankles 0.039 H, hip width 0.191 H.
  const body = twin.body, Hm = body.height_m, neck = body.neck_height_m, sw = body.shoulder_width_m;
  const hipZ = body.hip_height_m || 0.53 * Hm, kneeZ = 0.285 * Hm, ankleZ = 0.039 * Hm, hipY = (0.191 * Hm) / 2;
  const figure = new THREE.Group(), trunk = new THREE.Group();  // the trunk pivots about the hips (samples[].torso.lean_deg)
  trunk.position.copy(v3([0, 0, hipZ]));
  const chest = new THREE.Mesh(new THREE.CapsuleGeometry(0.12, Math.max(0.05, neck - hipZ - 0.3), 8, 20), assumed);
  chest.scale.set((sw / 2 + 0.01) / 0.12, 1, 0.85);
  chest.position.set(0, (neck - hipZ) / 2 - 0.01, 0);
  trunk.add(chest);
  for (const x of [sw / 2, -sw / 2]) trunk.add(ball(0.056, assumed).translateX(x).translateY(neck - hipZ));
  const pelvis = ball(0.12, assumed);
  pelvis.scale.set(1.45, 0.9, 1.05);
  pelvis.position.copy(v3([0, 0, hipZ + 0.04]));
  const neckTube = tube(0.052, 0.045, assumed);
  figure.add(trunk, pelvis, neckTube);
  for (const y of [hipY, -hipY]) {
    const thigh = tube(0.075, 0.055, assumed), shin = tube(0.052, 0.04, assumed), knee = ball(0.054, assumed);
    const foot = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.06, 0.24), assumed);
    span(thigh, v3([0, y, hipZ]), v3([0.01, y * 0.92, kneeZ]));
    span(shin, v3([0.01, y * 0.92, kneeZ]), v3([0, y * 0.88, ankleZ]));
    knee.position.copy(v3([0.01, y * 0.92, kneeZ]));
    foot.position.copy(v3([0.06, y * 0.88, 0.03]));
    figure.add(thigh, shin, knee, foot);
  }
  // The head sits at the glasses, in the camera's own axes (three.js camera: +Y up, -Z forward): skull behind the eyes,
  // the glasses' frame, and the view cone (white: tilt read off the photo; grey: level, assumed).
  const ghostLine = new THREE.LineBasicMaterial({ color: 0x9ca0a6, transparent: true, opacity: 0.45 });
  const tiltLine = new THREE.LineBasicMaterial({ color: 0xf0f1f2, transparent: true, opacity: 0.7 });
  const headGroup = new THREE.Group();
  const skull = ball(0.1, assumed);
  skull.scale.set(0.82, 1.08, 1);
  skull.position.set(0, 0.02, 0.085);
  const glasses = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.035, 0.018), dark);
  glasses.position.set(0, 0, -0.004);
  const corners = [[0, 0], [W, 0], [W, H], [0, H]].map(([u, v]) =>
    new THREE.Vector3(((u - K[0][2]) / K[0][0]) * 0.4, -((v - K[1][2]) / K[1][1]) * 0.4, -0.4));
  const cone = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(
    corners.flatMap((c, i) => [new THREE.Vector3(), c, c, corners[(i + 1) % 4]])), ghostLine);
  headGroup.add(skull, glasses, cone);
  for (const x of [0.074, -0.074]) headGroup.add(new THREE.Mesh(new THREE.BoxGeometry(0.008, 0.012, 0.12), dark).translateX(x).translateY(0.005).translateZ(0.055));
  scene.add(figure, headGroup);
  const neckTop = new THREE.Vector3(0, neck - hipZ, 0), neckBase = new THREE.Vector3(), headBase = new THREE.Vector3();
  function placeHead(head) {
    const m = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...head.q));
    const q = new THREE.Quaternion().setFromRotationMatrix(W2T.clone().multiply(m).multiply(CV2GL));
    const eye = v3(head.p);
    headGroup.position.copy(eye);
    headGroup.quaternion.copy(q);
    first.position.copy(eye);  // first person: the camera at the glasses, with the head's orientation
    first.quaternion.copy(q);
    cone.material = head.kind === "estimated" ? tiltLine : ghostLine;
    headGroup.updateMatrixWorld();
    span(neckTube, trunk.localToWorld(neckBase.copy(neckTop)), headBase.set(0, -0.075, 0.09).applyMatrix4(headGroup.matrixWorld));
  }

  // Per side: a robot arm (shoulder, elbow by IK, wrist) ending in a claw, and the human hand it is driven by (Hands).
  // The claw is the T2's (robot_sim.add_grippers): palm 4 x 11 x 3 cm, two fingers 2.4 x 1.2 x 6 cm sliding along +Y,
  // 0-12 cm apart; frame +Y closing, +Z approach, the grasp point 6.5 cm out from its base.
  const FINGER_BONES = BONES.filter(([a, b]) => b - a === 1 && a !== 0);
  const PALM = [[0, 1, 5], [0, 5, 9], [0, 9, 13], [0, 13, 17]];
  const palmSkin = clay(SKIN);
  palmSkin.side = THREE.DoubleSide;
  const solid = [skin, palmSkin, steel, servo];  // see-through in first person, so the photo's hands show under them
  const parts = {};
  for (const [side, color] of Object.entries(SIDES)) {
    const accent = metal(new THREE.Color(color).multiplyScalar(0.85));
    solid.push(accent);
    const group = new THREE.Group(), hand = new THREE.Group(), claw = new THREE.Group();
    const upper = tube(0.045, 0.04, steel), fore = tube(0.04, 0.034, steel), link = tube(0.03, 0.03, steel);
    const shoulder = ball(0.05, accent), elbow = ball(0.045, accent), wrist = ball(0.034, servo);
    const clawBase = slab(0.04, 0.11, 0.03, steel), band = slab(0.042, 0.112, 0.008, accent);
    clawBase.position.z = 0.015;
    band.position.z = 0.004;
    const jaws = [slab(0.024, 0.012, 0.06, steel), slab(0.024, 0.012, 0.06, steel)];
    jaws.forEach((jaw) => { jaw.position.z = 0.06; });
    claw.add(clawBase, band, ...jaws);
    const fingers = FINGER_BONES.map(() => tube(0.0085, 0.0075, skin));
    const knuckles = Array.from({ length: 21 }, () => ball(0.0095, skin));
    const palmGeo = new THREE.BufferGeometry();
    palmGeo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(PALM.length * 9), 3));
    const palm = new THREE.Mesh(palmGeo, palmSkin);
    hand.add(palm, ...fingers, ...knuckles);
    const lineSegs = (color, opacity) => {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(12), 3));
      return new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ color, transparent: true, opacity }));
    };
    const convert = lineSegs(0xf0f1f2, 0.9), miss = lineSegs(0xd9776b, 0.95);  // thumb/index tips -> jaws; T2 grasp -> target
    group.add(upper, fore, shoulder, elbow, wrist, link, claw, hand, convert, miss);
    scene.add(group);
    parts[side] = { group, upper, fore, shoulder, elbow, wrist, link, claw, jaws, jawZ: 0.06, clawParts: [clawBase, band, ...jaws], hand, palm,
      fingers, knuckles, convert, miss };
  }
  const M = new THREE.Matrix4(), approach = new THREE.Vector3(), clawBaseAt = new THREE.Vector3();
  const reachOk = twin.robot?.reach_ok_m ?? 0.02;  // a T2 grasp point within this of its target reaches it
  // A claw at a grasp point (worker metres) with a claw -> worker rotation (Matrix4) and an opening; faint when its
  // opening is unknown (the thumb or index tip was left out: posed from the palm instead, drawn half open).
  function placeClaw(p, grip, rot, width, faint) {
    M.copy(W2T).multiply(rot);
    p.claw.quaternion.setFromRotationMatrix(M);
    approach.setFromMatrixColumn(M, 2);
    p.claw.position.copy(v3(grip)).addScaledVector(approach, -0.065);
    p.jaws[0].position.set(0, 0.006 + width / 2, p.jawZ);
    p.jaws[1].position.set(0, -0.006 - width / 2, p.jawZ);
    for (const m of p.clawParts) m.material = faint ? clawGhost : m.userData.material;
    return clawBaseAt.copy(p.claw.position).addScaledVector(approach, 0.015);
  }
  let showHands = false;
  const setLine = (line, pairs) => {
    const a = line.geometry.attributes.position;
    pairs.forEach(([u, w], i) => { a.setXYZ(2 * i, u.x, u.y, u.z); a.setXYZ(2 * i + 1, w.x, w.y, w.z); });
    a.needsUpdate = true;
    line.geometry.computeBoundingSphere();
  };

  // The worker as a Booster T2 (the dashboard's robot model, GET /robots/t2.glb: one mesh per link at its standing
  // pose, Augur world axes +X forward, +Y up). Its body is scaled so its shoulders sit at the worker's shoulder height,
  // shifted so they sit above the worker's (twin.robot offset_m); the upper body leans about its hip axis (pivot_m) by
  // the T2's lean (samples[].t2_head.lean_deg, else the worker's). Its arms and head are its own links, posed by
  // worker_twin.py (samples[].<side>.t2.bodies, samples[].t2_head.bodies), its hands Booster's YS grippers (the twin's
  // own GLB, robot.gripper.glb); a twin without those keeps arms drawn through the data's elbow and wrist and the head at
  // the glasses. Without the model (robots not built on this server) the clay figure stays.
  const robot = {};
  (async () => {
    const { GLTFLoader } = await import("three/addons/loaders/GLTFLoader.js");
    const R = twin.robot || {}, load = async (url) => new GLTFLoader().parseAsync(await (await api(url)).arrayBuffer(), "");
    const gltf = await load("/robots/t2.glb");
    // The YS gripper links from the twin's GLB; without it (missing or unreadable) the arms are drawn without grippers.
    const grip = R.gripper?.glb ? await load(`/files/worker-twins/${jobId}/${encodeURIComponent(R.gripper.glb)}`).catch(() => null) : null;
    const shade = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.15 });
    const take = (name) => {
      const node = grip?.scene.getObjectByName(name) || gltf.scene.getObjectByName(name);
      if (!node) return null;
      node.removeFromParent();
      node.traverse((m) => { if (m.isMesh && m.geometry.hasAttribute("color")) m.material = shade; });
      node.updateMatrix();
      return node;
    };
    const scale = R.scale || neck / gltf.scene.getObjectByName("left_shoulder_pitch_link").position.y;
    const offset = new THREE.Vector3(...(R.offset_m || [0, 0, 0]));
    const pivot = R.pivot_m ? new THREE.Vector3(...R.pivot_m) : new THREE.Vector3(0, hipZ / scale, 0);
    const body = new THREE.Group(), upper = new THREE.Group(), inner = new THREE.Group();
    body.rotation.y = Math.PI / 2;  // Augur world (+X forward, +Z right) to this scene (-Z forward, +X right)
    body.scale.setScalar(scale);
    upper.position.copy(pivot);  // the lean pivot: the hips
    inner.position.copy(offset).sub(pivot);
    upper.add(inner);
    body.add(upper);
    for (const name of ["trunk", "waist_pitch_link", "waist_roll_link", "waist_yaw_link"]) inner.add(take(name));
    for (const side of ["left", "right"]) {
      for (const link of ["hip_pitch", "hip_roll", "hip_yaw", "knee_pitch", "ankle_pitch", "ankle_roll"]) {
        const node = take(`${side}_${link}_link`);
        node.position.add(offset);
        body.add(node);
      }
    }
    const shoulders = Object.fromEntries(["left", "right"].map((side) => [side, gltf.scene.getObjectByName(`${side}_shoulder_pitch_link`).position.clone()]));
    // Arms (and the head on its neck): the T2's own links, posed per sample in the same scaled Augur frame (shown in
    // first person too, so they get their own group).
    const armGroup = new THREE.Group();
    armGroup.rotation.y = Math.PI / 2;
    armGroup.scale.setScalar(scale);
    // Head: on the T2's own neck when the twin has its pose (samples[].t2_head); else its links relative to the
    // head-pitch body, set in the glasses' camera frame so the T2's face (~10 cm ahead of the joint, 6 cm up) sits at them.
    const head = new THREE.Group(), onNeck = samples.some((x) => x.t2_head);
    const toHead = gltf.scene.getObjectByName("head_pitch_link").matrix.clone().invert();
    head.quaternion.setFromRotationMatrix(W2T);
    head.scale.setScalar(scale);
    head.position.set(0.1, 0, 0.06).applyMatrix4(W2T).multiplyScalar(-scale);
    const headNodes = ["head_yaw_link", "head_pitch_link"].map((name) => {
      const node = take(name);
      if (onNeck) {
        node.visible = false;
        armGroup.add(node);
      } else {
        toHead.clone().multiply(node.matrix).decompose(node.position, node.quaternion, node.scale);
        head.add(node);
      }
      return node;
    });
    const names = twin.robot?.bodies || ["shoulder_pitch_link", "shoulder_roll_link", "elbow_pitch_link", "elbow_yaw_link",
      "wrist_pitch_link", "wrist_yaw_link", "augur_gripper", "augur_finger_a", "augur_finger_b"];
    const arms = Object.fromEntries(["left", "right"].map((side) => [side, names.map((name) => {
      const node = take(`${side}_${name}`);
      if (node) {
        node.visible = false;
        armGroup.add(node);
      }
      return node;
    })]));
    solid.push(shade);
    scene.add(body, armGroup);
    headGroup.add(head);
    skull.visible = figure.visible = false;
    Object.assign(robot, { body, upper, inner, shoulders, arms, armGroup, gripperAt: names.indexOf("augur_gripper"), headNodes: onNeck ? headNodes : null });
    body.visible = mode === "third";
    if (samples[showing]) show(showing);
  })().catch(() => {});  // no robot model here: keep the clay figure
  // Photo with the 2D joints (raw photo pixels), and the photos fetched on demand.
  const photo = h("canvas", { width: W, height: H, style: "width:100%;height:auto;display:block;border-radius:8px;background:#000",
    role: "img", "aria-label": "Glasses photo nearest this moment, with the 2D hand joints drawn on it" });
  const photoNote = h("p", { class: "hint" });
  const images = new Map(), clips = new Map(), urls = [];
  const root = twin.source?.photo_root;
  const fileUrl = (rel) => `/files/${`${root}/${rel}`.split("/").map(encodeURIComponent).join("/")}`;
  function image(file) {
    if (!images.has(file)) {
      images.set(file, fetchBlob({ url: fileUrl(file) }).then((blob) => new Promise((ok, bad) => {
        const im = new Image(), src = URL.createObjectURL(blob);
        urls.push(src);
        im.onload = () => ok(im); im.onerror = () => bad(new Error("not an image"));
        im.src = src;
      })));
    }
    return images.get(file);
  }
  // A saved video segment, fetched whole once and held in a <video> element that is seeked to each picture.
  function clip(i) {
    if (!clips.has(i)) {
      const loading = (n) => { photoNote.textContent = `Loading the video: ${(n / 1e6).toFixed(0)} MB so far…`; };
      clips.set(i, fetchBlob({ url: fileUrl(twin.source.video[i].file) }, undefined, loading).then((blob) => new Promise((ok, bad) => {
        const v = document.createElement("video"), src = URL.createObjectURL(blob);
        urls.push(src);
        Object.assign(v, { muted: true, preload: "auto", playsInline: true });
        v.onloadeddata = () => ok(v);
        v.onerror = () => bad(new Error("this browser can't play the saved video"));
        v.src = src;
      })));
    }
    return clips.get(i);
  }
  // The sample's picture: its own video frame when the run saved the video, else the nearest JPEG. null when a
  // later seek took the video elsewhere (that call draws instead).
  async function pictureFor(p) {
    if (p.video == null) return image(p.file);
    const v = await clip(p.video), at = p.t_s + 0.005;  // just inside the picture's own time slot
    if (Math.abs(v.currentTime - at) > 1e-3) v.currentTime = at;
    while (v.seeking) await new Promise((ok) => v.addEventListener("seeked", ok, { once: true }));
    return Math.abs(v.currentTime - at) <= 1e-3 ? v : null;
  }
  let showing = -1;
  async function drawPhoto(s) {
    const g = photo.getContext("2d");
    const joints = () => {
      for (const side of ["left", "right"]) {
        const uv = s[side]?.joints_2d;
        if (!uv) continue;
        g.strokeStyle = g.fillStyle = SIDES[side];
        g.lineWidth = 3;
        for (const [a, b] of BONES) if (uv[a] && uv[b]) { g.beginPath(); g.moveTo(uv[a][0], uv[a][1]); g.lineTo(uv[b][0], uv[b][1]); g.stroke(); }
        for (const p of uv) if (p) { g.beginPath(); g.arc(p[0], p[1], 5, 0, 2 * Math.PI); g.fill(); }
      }
    };
    if (!root || !s.photo) {
      g.fillStyle = "#000"; g.fillRect(0, 0, W, H); joints();
      photoNote.textContent = "No photos stored with this twin; the joints are drawn on black.";
      return;
    }
    const far = s.photo.dt_s > 0.5;
    const note = s.photo.video != null
      ? `Video frame ${s.photo.frame_id}: the picture these 2D joints came from. Dots: Vision's 2D joints of the hands placed in 3D (measured).`
      : far ? `No photo within 0.5 s: this is the nearest, ${s.photo.dt_s.toFixed(1)} s away, so the joints (from this moment) may miss the hands.`
        : `Photo ${s.photo.dt_s.toFixed(2)} s from this hand sample. Dots: Vision's 2D joints of the hands placed in 3D (measured).`;
    photoNote.textContent = note;
    try {
      const im = await pictureFor(s.photo);
      if (!im || samples[showing] !== s) return;
      photoNote.textContent = note;  // replaces a "Loading the video" note
      g.drawImage(im, 0, 0, W, H);
      backdrop.getContext("2d").drawImage(im, 0, 0, W, H);
      dirty = true;
    } catch (e) { g.fillStyle = "#000"; g.fillRect(0, 0, W, H); photoNote.textContent = `Couldn't load the photo: ${e.message}`; }
    joints();
  }

  function show(i) {
    showing = i;
    const s = samples[i];
    if (!s) return;
    const lean = THREE.MathUtils.degToRad(s.torso?.lean_deg || 0);  // forward lean about the hips
    trunk.rotation.x = -lean;
    figure.updateMatrixWorld(true);
    if (robot.body) {  // Augur world: forward is +X, so a forward lean turns about +Z the negative way
      robot.upper.rotation.z = s.t2_head ? -THREE.MathUtils.degToRad(s.t2_head.lean_deg) : -lean;
      robot.body.updateMatrixWorld(true);
    }
    for (const side of ["left", "right"]) {
      const d = s[side], p = parts[side], t2 = robot.arms && d?.t2;
      p.group.visible = Boolean(d);
      robot.arms?.[side].forEach((node, k) => {  // the T2's own arm, posed by its IK; hidden while this hand is not seen
        if (!node) return;
        node.visible = Boolean(t2);
        if (t2) { const b = t2.bodies[k]; node.position.set(b[0], b[1], b[2]); node.quaternion.set(b[3], b[4], b[5], b[6]); }
      });
      if (!d) continue;
      const [el, wr] = [d.elbow, d.wrist].map(v3);
      const sh = robot.body ? robot.inner.localToWorld(robot.shoulders[side].clone()) : v3(d.shoulder);  // the T2's shoulder
      span(p.upper, sh, el);
      span(p.fore, el, wr);
      p.shoulder.position.copy(sh);
      p.elbow.position.copy(el);
      p.wrist.position.copy(wr);
      let base;
      if (d.claw) base = placeClaw(p, d.claw.p, new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...d.claw.q)), d.claw.width_m, false);
      else {  // from the palm: closing across it, approach along it (as mentra_retarget.gripper does without tips)
        const palmRot = new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion(...d.wrist_q));
        const y = new THREE.Vector3().setFromMatrixColumn(palmRot, 2).negate(), z = new THREE.Vector3().setFromMatrixColumn(palmRot, 1);
        const grip = new THREE.Vector3(...d.joints[9]).addScaledVector(z, 0.03);
        base = placeClaw(p, grip.toArray(), new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z), 0.06, true);
      }
      span(p.link, wr, base);
      const target = d.claw ? v3(d.claw.p) : clawBaseAt.clone().addScaledVector(approach, 0.05);  // the claw's grasp point
      for (const m of [p.upper, p.fore, p.shoulder, p.elbow, p.wrist, p.link]) m.visible = !t2;  // the human-chain arm, without T2 IK
      if (t2) {  // the claw drawn from the hand is the T2's target: faint, shown when the T2 misses it or with "Hand -> claw"
        for (const m of p.clawParts) m.material = clawGhost;
        const missed = t2.reach_error_m > reachOk;
        p.claw.visible = missed || showHands;
        p.miss.visible = missed;
        if (missed) {  // from the T2's grasp point (older twins: 6.5 cm out on Augur's gripper)
          robot.armGroup.updateMatrixWorld(true);
          const at = t2.grasp ? robot.armGroup.localToWorld(new THREE.Vector3(...t2.grasp))
            : robot.arms[side][robot.gripperAt].localToWorld(new THREE.Vector3(0, 0, 0.065));
          setLine(p.miss, [[at, target]]);
        }
      } else {
        p.claw.visible = true;
        p.miss.visible = false;
      }
      p.hand.visible = showHands;
      // Hand -> claw: the claw sits midway between the thumb and index tips, closing along thumb -> index, opened by
      // their gap; the lines join each tip to its jaw (+Y jaw: index side).
      p.convert.visible = Boolean(showHands && d.claw && d.joints[4] && d.joints[8]);
      if (p.convert.visible) {
        p.claw.updateMatrixWorld(true);
        setLine(p.convert, [[v3(d.joints[8]), p.jaws[0].getWorldPosition(new THREE.Vector3())],
          [v3(d.joints[4]), p.jaws[1].getWorldPosition(new THREE.Vector3())]]);
      }
      const pts = d.joints.map((j) => j && v3(j));  // a finger left out stays out
      FINGER_BONES.forEach(([a, b], k) => { if (pts[a] && pts[b]) span(p.fingers[k], pts[a], pts[b]); else p.fingers[k].visible = false; });
      pts.forEach((q, k) => { p.knuckles[k].visible = Boolean(q); if (q) p.knuckles[k].position.copy(q); });
      const pos = p.palm.geometry.attributes.position;  // the palm joints are always there when a hand is placed
      PALM.forEach((tri, n) => tri.forEach((k, m) => pts[k] && pos.setXYZ(3 * n + m, pts[k].x, pts[k].y, pts[k].z)));
      pos.needsUpdate = true;
      p.palm.geometry.computeVertexNormals();
      p.palm.geometry.computeBoundingSphere();
    }
    placeHead(s.head);
    if (robot.headNodes && s.t2_head) {  // the T2's head on its own neck; the glasses and view cone stay where the data has them
      robot.headNodes.forEach((node, k) => {
        const b = s.t2_head.bodies[k];
        node.position.set(b[0], b[1], b[2]);
        node.quaternion.set(b[3], b[4], b[5], b[6]);
        node.visible = true;
      });
    }
    clock.textContent = `${s.t.toFixed(1)} s / ${end.toFixed(1)} s`;
    cursor.style.left = `${end ? (100 * s.t) / end : 0}%`;
    now.textContent = [describe("Left", "left", s), describe("Right", "right", s), s.head.kind === "estimated"
      ? `Head ${s.head.pitch_deg}° down, ${s.head.roll_deg}° roll (from photo lines)` : "Head assumed level (no photo gave gravity)"].join(" · ");
    drawPhoto(s);
    dirty = true;
  }

  // Timeline: play, scrub, speed; under it which samples have each hand placed (gaps stay empty).
  let t = 0, playing = false, speed = 1, mode = "third", dirty = true, last = performance.now(), idx = -1, raf = 0;
  const scrub = h("input", { type: "range", min: 0, max: end, step: 0.01, value: 0, style: "flex:1;min-width:160px", "aria-label": "Time in the recording" });
  scrub.addEventListener("input", () => { t = Number(scrub.value); });
  const clock = h("span", { class: "mono", style: "font-size:13px;min-width:120px" });
  const play = h("button", { type: "button", "aria-pressed": "false", onclick: () => {
    playing = !playing;
    play.textContent = playing ? "Pause" : "Play";
    play.setAttribute("aria-pressed", String(playing));
  } }, "Play");
  const pace = h("select", { "aria-label": "Playback speed", style: "width:auto", onchange: () => { speed = Number(pace.value); } },
    [0.25, 0.5, 1, 2, 4].map((x) => h("option", { value: x, selected: x === 1 }, `${x}x`)));
  const views = [["third", "Third person"], ["first", "First person"]].map(([id, label]) => h("button", { type: "button", "aria-pressed": String(id === mode),
    title: id === "first" ? "From the glasses, over the photo: the hands should land on the hands in the photo" : "Orbit around the worker", onclick: (ev) => {
      mode = id;
      for (const b of views) b.setAttribute("aria-pressed", String(b === ev.currentTarget));
      headGroup.visible = grid.visible = mode === "third";  // the arms, claws and hands stay
      figure.visible = mode === "third" && !robot.body;
      if (robot.body) robot.body.visible = mode === "third";
      for (const m of solid) Object.assign(m, { transparent: mode === "first", opacity: mode === "first" ? 0.45 : 1, depthWrite: mode === "third", needsUpdate: true });
      controls.enabled = mode === "third";
      renderer.setClearColor(0x0c0d0e, mode === "third" ? 1 : 0);
      backdrop.hidden = mode !== "first";
      if (samples[showing]) drawPhoto(samples[showing]);
      fit();
    } }, label));
  const strip = h("canvas", { width: 1000, height: 16, style: "width:100%;height:16px;display:block;background:#131517;border-radius:4px",
    role: "img", "aria-label": "When each hand is placed: top copper left, bottom blue right; gaps are empty" });
  const cursor = h("div", { style: "position:absolute;top:-2px;bottom:-2px;width:2px;margin-left:-1px;background:#f0f1f2;left:0" });
  // What this moment shows: each hand placed (with how many fingers) or the length of the gap it sits in.
  const now = h("p", { class: "twin-now", "aria-live": "off" });
  const placedAt = { left: samples.filter((x) => x.left).map((x) => x.t), right: samples.filter((x) => x.right).map((x) => x.t) };
  const gapAround = (side, time) => {
    const times = placedAt[side], next = times.findIndex((x) => x > time);
    return (next < 0 ? end : times[next]) - (next < 0 ? times.at(-1) ?? 0 : next > 0 ? times[next - 1] : 0);
  };
  const describe = (label, side, x) => {
    const d = x[side];
    if (!d) return `${label}: not placed, in a ${gapAround(side, x.t).toFixed(1)} s gap`;
    const missing = Object.keys(d.fingers_missing || {});
    const t2 = d.t2, axes = t2 && t2.approach_error_deg !== undefined ? ` (claw axes ${Math.round(Math.max(t2.approach_error_deg, t2.closing_error_deg ?? 0))}° off)` : "";
    const reach = t2 ? `${t2.reach_error_m > reachOk ? `, T2 ${Math.round(t2.reach_error_m * 100)} cm short` : ", T2 reaches it"}${axes}`
      + (t2.gap_m !== undefined ? `, gripper ${Math.round(t2.gap_m * 1000)} mm` : "") : "";
    return `${label}: ${d.claw ? `claw ${Math.round(d.claw.width_m * 1000)} mm open` : "claw opening unknown (pale)"}${reach}, ${5 - missing.length} of 5 fingers${missing.length ? ` (no ${missing.join(", ")})` : ""}${d.reach_ok ? "" : ", wrist beyond the arm's reach"}`;
  };
  {
    const g = strip.getContext("2d");
    for (const s of samples) {
      const x = end ? Math.floor((s.t / end) * 999) : 0;
      if (s.left) { g.fillStyle = SIDES.left; g.fillRect(x, 1, 2, 6); }
      if (s.right) { g.fillStyle = SIDES.right; g.fillRect(x, 9, 2, 6); }
    }
  }
  renderer.setClearColor(0x0c0d0e, 1);
  // First person draws the 3D over the sample's own picture (the backdrop), which must keep the picture's shape.
  const backdrop = h("canvas", { width: W, height: H, hidden: true, style: "position:absolute;inset:0;width:100%;height:100%" });
  const view3d = h("div", { style: "position:relative;flex:none;background:#0c0d0e" }, backdrop, renderer.domElement);
  const stage = h("div", { class: "twin-stage" }, view3d);
  const inset = h("div", { class: "twin-inset" }, photo, photoNote);
  const handsButton = h("button", { type: "button", "aria-pressed": "false",
    title: "Show each hand and the claw it sets: between the thumb and index tips, opened by their gap", onclick: () => {
    showHands = !showHands;
    handsButton.setAttribute("aria-pressed", String(showHands));
    if (samples[showing]) show(showing);
  } }, "Hand → claw");
  const photoButton = h("button", { type: "button", "aria-pressed": "true", onclick: () => {
    inset.hidden = !inset.hidden;
    photoButton.setAttribute("aria-pressed", String(!inset.hidden));
  } }, "Photo");
  // Full screen through the browser; where it refuses (an embedded view), the viewer fills the window instead.
  const isFull = () => document.fullscreenElement === box || box.classList.contains("twin-max");
  const setMax = (on) => { box.classList.toggle("twin-max", on); onFullscreen(); };
  const fullButton = h("button", { type: "button", onclick: () => {
    if (document.fullscreenElement === box) return document.exitFullscreen().catch(() => {});
    if (box.classList.contains("twin-max")) return setMax(false);
    (box.requestFullscreen ? box.requestFullscreen() : Promise.reject(new Error("no fullscreen"))).catch(() => setMax(true));
  } }, "Full screen");
  const box = h("div", { class: "twin-box", tabindex: "0", "aria-label": "Worker twin viewer: Space plays or pauses, the arrow keys step one hand sample, F toggles full screen" },
    stage, now, inset,
    h("div", { class: "twin-bar" }, h("div", { class: "row" }, play, scrub, clock, pace, ...views, handsButton, photoButton, fullButton),
      h("div", { style: "position:relative;margin-top:6px" }, strip, cursor)));
  // Third person fills the box; first person keeps the photo's own shape, so the photo behind it lines up.
  function fit() {
    const bw = stage.clientWidth, bh = stage.clientHeight;
    if (!bw || !bh) return;
    let w = bw, ht = bh;
    if (mode === "first") { if (bw / bh > W / H) w = (bh * W) / H; else ht = (bw * H) / W; }
    Object.assign(view3d.style, { width: `${w}px`, height: `${ht}px` });
    renderer.setSize(w, ht, false);
    third.aspect = w / ht;
    third.updateProjectionMatrix();
    dirty = true;
  }
  const resize = new ResizeObserver(fit);
  resize.observe(stage);
  const onFullscreen = () => { fullButton.textContent = isFull() ? "Exit full screen" : "Full screen"; };
  document.addEventListener("fullscreenchange", onFullscreen);
  box.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && box.classList.contains("twin-max")) return setMax(false);
    if (ev.target !== box || !samples.length) return;
    if (ev.key === " ") { ev.preventDefault(); play.click(); }
    else if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") {
      ev.preventDefault();
      if (playing) play.click();
      t = samples[Math.min(samples.length - 1, Math.max(0, idx + (ev.key === "ArrowRight" ? 1 : -1)))].t;
      scrub.value = t;
    } else if (ev.key === "f" || ev.key === "F") fullButton.click();
  });
  controls.addEventListener("change", () => { dirty = true; });

  const indexAt = (time) => {
    let lo = 0, hi = samples.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (samples[mid].t <= time) lo = mid; else hi = mid - 1; }
    return lo;
  };
  function frame(now) {
    raf = requestAnimationFrame(frame);
    if (playing) { t += ((now - last) / 1000) * speed; if (t > end) t = 0; scrub.value = t; }
    last = now;
    const i = indexAt(t);
    if (i !== idx) { idx = i; show(i); }
    if (dirty) { dirty = false; renderer.render(scene, mode === "first" ? first : third); }
  }
  if (samples.length) raf = requestAnimationFrame(frame);

  const s = twin.summary || {}, lens = twin.lens;
  const node = h("div", {},
    samples.length ? null : empty("This twin has no samples: the recording has no hand records."),
    box,
    h("div", { class: "facts", style: "margin-top:10px" }, twin.synthetic ? syntheticTag() : chip("real capture", "measured", "Mentra Live glasses recording; every estimate and assumption is flagged in worker_twin.json"),
      chip("measured: 2D joints, photos", "measured"), chip(`estimated: Booster T2 arms (its own joints, by IK) and ${twin.robot?.gripper?.glb ? "YS grippers" : "claws"}, from the hands`, "wait"), chip("red line: T2 short of the hand's claw", "bad"),
      chip("estimated: head tilt (white cone)", "wait"), chip("assumed: the body (a Booster T2), its lean, head position", "off"), chip("assumed: level head (grey cone)", "off"),
      h("span", { class: "chip off" }, h("span", { style: `color:${SIDES.left}` }, "left"), " / ", h("span", { style: `color:${SIDES.right}` }, "right"), " sleeve")),
    h("p", { class: "hint" }, `Limits: ${twin.limits}. The posture is assumed: the neck bends first, then the trunk leans at the hips; the trunk turns with the head.`),
    h("p", { class: "hint" }, `Coverage: left hand placed in ${pct(s.left_share)} of ${s.samples} samples, right in ${pct(s.right_share)}; `,
      `longest gap ${Math.max(s.longest_gap?.left?.s || 0, s.longest_gap?.right?.s || 0).toFixed(1)} s. Fingers left out, never guessed: `,
      `${s.fingers_missing?.implausible || 0} implausible, ${s.fingers_missing?.depth_ambiguous || 0} depth-ambiguous, ${s.fingers_missing?.low_confidence || 0} low confidence.`),
    s.head && h("p", { class: "hint" }, `Head tilt read off the photos in ${pct(s.head.samples_estimated_share)} of samples (${s.head.kept} of ${s.head.photos} photos kept`,
      s.head.pitch_down_deg_p10_50_90 ? `, median ${s.head.pitch_down_deg_p10_50_90[1]}° down` : "", "); elsewhere level (assumed). Head position and turning are unknown."),
    s.reach && h("p", { class: "hint" }, `${pct(s.reach.out_of_reach_share)} of placed wrists are beyond the canonical arm's reach (${s.reach.arm_m} m), shown where measured, not clamped. `,
      `Likely causes: ${s.reach.candidate_causes.join("; ")}.`),
    h("p", { class: "hint" }, `Hand scale ${s.hand_scale} (${s.hand_scale_source}). Lens ${lens.kind}: ${lens.hfov_deg}° wide (${lens.source}). `,
      s.reprojection_px?.palm ? `Fitted palms land ${s.reprojection_px.palm.median} px (median) from the 2D joints in the photos. ` : "",
      `Wearer's height ${twin.body.height_m} m (${twin.body.kind}).`));
  return {
    node,
    dispose() {
      cancelAnimationFrame(raf);
      resize.disconnect();
      document.removeEventListener("fullscreenchange", onFullscreen);
      if (document.fullscreenElement === box) document.exitFullscreen().catch(() => {});
      controls.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      urls.forEach((u) => URL.revokeObjectURL(u));
    },
  };
}
