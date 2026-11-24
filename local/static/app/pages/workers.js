// Workers: a Mentra glasses recording on its own path, no room and no phone scan. The worker_twin job
// (local/worker_twin.py) lifts the wearer's 2D hand joints into 3D and solves the arms; this page lists the
// glasses recordings, starts the job and plays the twin back beside the photo it came from.
import { api, fetchBlob, locked, postJSON, postJob } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, failure, h, header, length, paint, skeleton, status, syntheticTag } from "../ui.js";

const SIDES = { left: "#d99668", right: "#7ea5c4" };  // copper, point-cloud blue
const storeJobs = () => live.store.jobs || [];  // the live store, for twinView (its own `live` is the video clock)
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
          h("p", {}, "Measured: the hands' 2D joints in every video picture (a hand tracker run on the whole video), the pictures and their timing."),
          h("p", {}, "Estimated: each hand in 3D (NVIDIA EgoHand on the GPU where installed, with its own hand-size estimate; else an average adult hand), the elbows (from the hand's direction), the head's tilt (from vertical lines in the pictures) and the robot's arms, hands and torso."),
          h("p", {}, "Predicted (always marked): a hand hidden or out of view for up to 1.5 s is bridged, and coasts to a stop for 0.5 s at the edge of a longer absence. Assumed: the body's proportions from the height you give, and its posture."),
          h("p", {}, "Per session: set the task the worker is doing, rebuild the objects they handle as 3D simulation assets (a GPU job that waits for the GPU to be free), and train the robot on the twin.")))));

  function row(c, twins, objects, trains) {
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
    const rented = live.rentedTag(latest) && chip(live.rentedTag(latest), "run");
    return h("div", { class: "item plain", style: "align-items:start" },
      h("div", { class: "item-main" },
        h("div", { class: "item-title" }, live.recordingName(c), state, rented, live.isSyntheticCapture(c) && syntheticTag()),
        h("div", { class: "item-meta" }, h("span", {}, length(c.summary?.duration_s)), c.summary?.device && h("span", {}, c.summary.device), h("span", {}, ago(c.uploaded_at))),
        s && h("div", { class: "item-meta" }, h("span", {}, `${s.samples} hand samples`), h("span", {}, `left hand placed in ${pct(s.left_share)}`),
          h("span", {}, `right in ${pct(s.right_share)}`), h("span", {}, `longest gap ${gap.toFixed(1)} s`)),
        latest?.state === "error" && h("p", { class: "note bad" }, latest.status?.message || "The job failed; see its run page."),
        h("div", { class: "row", style: "margin-top:6px" }, h("label", { for: height.id, style: "margin:0" }, "Wearer's height (m)"), height, go,
          ready && h("a", { class: "button primary", href: `#/workers/${ready.job_id}` }, "Open twin")),
        sessionTools(c, ready, objects, trains),
        out));
  }

  // Per session: the task the worker is doing (the recording's label), and on its newest finished twin the two GPU
  // jobs: "Build 3D objects" (twin_objects) and "Train robot" (twin_train, which uses the newest objects built for it).
  function sessionTools(c, ready, objects, trains) {
    const note = status();
    const task = h("input", { type: "text", value: c.label?.task || "", placeholder: "e.g. dishes", maxlength: 200, id: `task-${c.capture_id}`,
      style: "width:180px" });
    const saveTask = h("button", { type: "button", onclick: async () => {
      saveTask.disabled = true;
      try {
        await postJSON(`/captures/${c.capture_id}/label`, { task: task.value.trim(), tags: c.label?.tags || [] });
        note.textContent = "Task saved.";
        live.refreshCaptures();
      } catch (e) { note.textContent = `Couldn't save the task: ${e.message}`; }
      saveTask.disabled = false;
    } }, "Save task");
    const start = (kind, request, label) => async () => {
      if (locked()) { note.textContent = "Enter the access key (bottom left) first."; return; }
      try {
        const job = await postJob(kind, request);
        note.replaceChildren(`${label} queued: it runs when the GPU is free. `, h("a", { href: `#/runs/${job.job_id}` }, "Follow it"));
        live.refresh();
      } catch (e) { note.textContent = e.status === 404 ? "This needs the server update: one restart turns it on." : `Couldn't start: ${e.message}`; }
    };
    const stateOf = (j, done) => !j ? null : j.state === "complete" ? chip(done, "ok") : j.state === "error" ? chip("failed", "bad")
      : j.state === "cancelled" ? chip("cancelled", "off") : chip(j.state === "queued" ? "waiting for the GPU" : `${live.progressOf(j)}%`, "run");
    const lastObjects = objects[0], lastTrain = trains[0];
    return h("div", {},
      h("div", { class: "row", style: "margin-top:6px;gap:6px;align-items:center" },
        h("label", { for: task.id, style: "margin:0" }, "Task"), task, saveTask),
      ready && h("div", { class: "row", style: "margin-top:6px;gap:6px;align-items:center" },
        h("button", { type: "button", onclick: start("twin_objects", { twin_job_id: ready.job_id }, "Building 3D objects") }, "Build 3D objects"),
        stateOf(lastObjects, "objects built"),
        h("button", { type: "button", class: "primary", onclick: start("twin_train", { twin_job_id: ready.job_id, minutes: 20 }, "Training") }, "Train robot"),
        stateOf(lastTrain, "trained"),
        lastTrain?.state === "complete" && h("a", { href: `#/workers/${ready.job_id}` }, "Results on the twin page")),
      note);
  }

  function update(store) {
    if (locked()) return paint(list, [["locked", () => empty("Enter the access key (bottom left) first.")]]);
    if (store.capturesError && !store.captures) return paint(list, [["err", () => failure(`Couldn't load recordings: ${store.capturesError}`, live.refreshCaptures)]]);
    if (!store.captures || !store.jobs) return paint(list, [["load", () => skeleton(3)]]);
    const glasses = store.captures.filter((c) => live.deviceOf(c.summary) === "Mentra");
    if (!glasses.length) return paint(list, [["e", () => empty("No glasses recordings yet. Upload a mentra-glasses zip under Recordings.", h("a", { class: "button", href: "#/recordings" }, "Go to recordings"))]]);
    const newest = (a, b) => (b.submitted_at || 0) - (a.submitted_at || 0);
    const twins = store.jobs.filter((j) => j.kind === "worker_twin").sort(newest);
    const of = (kind, twinIds) => store.jobs.filter((j) => j.kind === kind && twinIds.has(j.status?.twin_job_id || live.requestOf(j).twin_job_id)).sort(newest);
    paint(list, glasses.map((c) => {
      const mine = twins.filter((j) => (j.status?.capture_id || live.requestOf(j).capture_id) === c.capture_id);
      const ids = new Set(mine.map((j) => j.job_id)), objects = of("twin_objects", ids), trains = of("twin_train", ids);
      const key = [c.capture_id, c.label?.task, ...[mine, objects, trains].map((js) => js.map((j) => [j.job_id, j.state, live.progressOf(j)]))];
      return [JSON.stringify(key), () => row(c, mine, objects, trains)];
    }));
  }
  return { update };
}

/** #/workers/<job id>: one twin, its viewer filling the page (and the screen, with Full screen). */
export function workerTwin(root, jobId) {
  let viewer = null, gone = false;
  const body = h("div", {}), training = trainingPanel(jobId);
  root.append(h("a", { class: "back", href: "#/workers" }, "← Workers"),
    header("Worker twin", "The wearer's head, arms and hands over time, with the glasses photo of each moment. Drag to orbit. Space plays, the arrow keys step one hand sample, F goes full screen."),
    body, training.node);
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
    training.update();
    viewer?.refresh?.();
  }
  return { update, dispose: () => { gone = true; viewer?.dispose(); } };
}

// "Train robot": the robot learns this twin's work in simulation (spatial/service/twin_train.py: imitation of the twin's
// own arm and finger motion, then reinforcement learning), as a twin_train job. Its runs for this twin are listed with
// their progress; a finished one shows its headline numbers, its learning curve and a rollout video.
function trainingPanel(jobId) {
  const fresh = h("input", { type: "checkbox" });
  const minutes = h("select", { "aria-label": "Training time", style: "width:auto" },
    [10, 20, 40, 90].map((m) => h("option", { value: m, selected: m === 20 }, `${m} min`)));
  const note = h("p", { class: "hint" });
  const button = h("button", { type: "button", class: "primary", onclick: async () => {
    if (locked()) { note.textContent = "Enter the access key (bottom left) first."; return; }
    button.disabled = true;
    try {
      const job = await postJob("twin_train", { twin_job_id: jobId, minutes: Number(minutes.value), fresh: fresh.checked });
      note.textContent = `Training queued (job ${job.job_id.slice(0, 8)}). It runs when the GPU is free.`;
      live.refresh();
    } catch (e) { note.textContent = `Couldn't start training: ${e.message}`; }
    button.disabled = false;
  } }, "Train robot");
  const runs = h("div", {});
  const shown = new Map();  // job id -> {state, node}
  const node = h("section", { class: "card", style: "margin-top:14px" },
    h("h2", {}, "Train the robot on this work"),
    h("p", { class: "hint" }, "The Booster T2 with Wuji hands learns this twin's arm and finger motion in simulation: first by imitating it, then by reinforcement learning that rewards following the worker and handling the objects. Simulated results: one recording teaches this run's motions, not the job in general; more recordings of the same work make it generalise."),
    h("div", { class: "row", style: "gap:8px;align-items:center" }, button, minutes,
      h("label", { class: "hint", title: "Unticked, each run carries on from this twin's last finished run, so more training keeps improving it" }, fresh, " start fresh")),
    h("p", { class: "hint" }, "Each run continues from the last one on this twin. Rows where the IK palm points the wrong way (over 15° off the worker's) are flagged: imitation leans on them less and reinforcement learning is rewarded for turning the palm right, so the share of good palm poses should rise run by run."),
    note, runs);
  function plot(curve) {
    const c = h("canvas", { width: 640, height: 160, style: "width:100%;max-width:640px;height:auto;background:#131517;border-radius:6px",
      role: "img", "aria-label": "Learning curve: mean reward per iteration" });
    const points = (Array.isArray(curve) ? curve : curve?.rl || curve?.points || []).filter((p) => Number.isFinite(p.mean_reward ?? p.reward));
    if (points.length > 1) {
      const g = c.getContext("2d"), ys = points.map((p) => p.mean_reward ?? p.reward), lo = Math.min(...ys), hi = Math.max(...ys);
      g.strokeStyle = "#d9a066"; g.lineWidth = 2; g.beginPath();
      points.forEach((p, i) => {
        const x = 8 + (624 * i) / (points.length - 1), y = 152 - (144 * ((p.mean_reward ?? p.reward) - lo)) / (hi - lo || 1);
        if (i) g.lineTo(x, y); else g.moveTo(x, y);
      });
      g.stroke();
      g.fillStyle = "#9ca0a6"; g.font = "12px sans-serif";
      g.fillText(`reward ${lo.toFixed(2)} to ${hi.toFixed(2)} over ${points.length} iterations`, 10, 16);
    }
    return c;
  }
  function table(metrics) {
    const rows = [];
    const walk = (prefix, value) => {
      if (value && typeof value === "object" && !Array.isArray(value)) Object.entries(value).forEach(([k, v]) => walk(prefix ? `${prefix} · ${k}` : k, v));
      else if (typeof value === "number" || typeof value === "string" || typeof value === "boolean") rows.push([prefix, typeof value === "number" ? +value.toFixed(4) : String(value)]);
    };
    walk("", metrics.headline || metrics);
    return h("table", { class: "facts-table", style: "font-size:13px;margin:6px 0" },
      rows.slice(0, 40).map(([k, v]) => h("tr", {}, h("td", { style: "padding:2px 10px 2px 0;color:var(--muted)" }, k), h("td", { class: "mono" }, String(v)))));
  }
  async function finished(id, into) {
    const file = (name) => `/files/twin-train/${id}/${name}`;
    const parts = [];
    try { parts.push(table(await (await api(file("metrics.json"))).json())); } catch { parts.push(h("p", { class: "hint" }, "No metrics file.")); }
    try { parts.push(plot(await (await api(file("curve.json"))).json())); } catch { /* no curve */ }
    try {
      const blob = await (await api(file("rollout.mp4"))).blob();
      parts.push(h("video", { src: URL.createObjectURL(blob), controls: true, muted: true, loop: true, playsInline: true,
        style: "width:100%;max-width:640px;border-radius:6px;margin-top:6px" }));
    } catch { /* no video */ }
    into.replaceChildren(...parts);
  }
  function update() {
    const mine = (live.store.jobs || []).filter((j) => j.kind === "twin_train" && (j.status?.twin_job_id || live.requestOf(j).twin_job_id) === jobId);
    for (const j of mine) {
      let row = shown.get(j.job_id);
      if (!row) {
        row = { state: null, head: h("p", { class: "mono", style: "margin:8px 0 2px" }), detail: h("div", {}) };
        shown.set(j.job_id, row);
        runs.prepend(h("div", { style: "border-top:1px solid var(--line);padding-top:6px" }, row.head, row.detail));
      }
      row.head.textContent = `${j.job_id.slice(0, 8)} · task ${j.status?.task || "?"} · ${j.state} · ${live.progressOf(j)}% · ${live.messageOf(j)}`;
      if (j.state !== row.state) {
        row.state = j.state;
        if (j.state === "complete") finished(j.job_id, row.detail);
        else if (j.state === "error") row.detail.replaceChildren(h("p", { class: "hint" }, h("a", { href: `#/runs/${j.job_id}` }, "Its run page and log")));
      }
    }
  }
  update();
  return { node, update };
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
.twin-bar{transition:opacity .4s}
/* Present: no measurement captions, a larger video, and the controls fade while playing (they return on a pointer move). */
.twin-caption{display:none}
.twin-box.twin-present .twin-now,.twin-box.twin-present .twin-inset .hint{display:none}
.twin-box.twin-present .twin-inset{width:min(40%,640px);padding:0;background:transparent}
.twin-box.twin-present.twin-first .twin-inset{display:none}
.twin-box.twin-present .twin-caption{display:block;position:absolute;top:16px;left:18px;max-width:52%;margin:0;
  font-size:15px;line-height:1.4;color:#ece8e2;text-shadow:0 1px 3px rgba(0,0,0,.6)}
.twin-box.twin-idle .twin-bar{opacity:0;pointer-events:none}
.twin-box.twin-idle{cursor:none}
@media (max-width:760px){.twin-box{height:auto}.twin-box.twin-max,.twin-box:fullscreen{overflow:auto}
  .twin-stage{position:relative;height:56vh}
  .twin-now,.twin-inset,.twin-bar,.twin-box.twin-present .twin-caption{position:static;width:auto;min-width:0;max-width:none;margin:8px}}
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
  const contact = (() => {  // a soft contact shadow under the figure (a painted disc, no shadow maps)
    const c = document.createElement("canvas");
    c.width = c.height = 128;
    const g = c.getContext("2d"), r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    r.addColorStop(0, "rgba(0,0,0,0.55)");
    r.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = r;
    g.fillRect(0, 0, 128, 128);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }));
    m.rotation.x = -Math.PI / 2;
    m.position.y = 0.002;
    return m;
  })();
  scene.add(contact);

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
  // The head sits at the camera, in the camera's own axes (three.js camera: +Y up, -Z forward): skull behind the eyes and
  // the view cone (white: tilt read off the photo; grey: level, assumed). No glasses are drawn: the robot wears none.
  const ghostLine = new THREE.LineBasicMaterial({ color: 0x9ca0a6, transparent: true, opacity: 0.45 });
  const tiltLine = new THREE.LineBasicMaterial({ color: 0xf0f1f2, transparent: true, opacity: 0.7 });
  const headGroup = new THREE.Group();
  const skull = ball(0.1, assumed);
  skull.scale.set(0.82, 1.08, 1);
  skull.position.set(0, 0.02, 0.085);
  const corners = [[0, 0], [W, 0], [W, H], [0, H]].map(([u, v]) =>
    new THREE.Vector3(((u - K[0][2]) / K[0][0]) * 0.4, -((v - K[1][2]) / K[1][1]) * 0.4, -0.4));
  const cone = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(
    corners.flatMap((c, i) => [new THREE.Vector3(), c, c, corners[(i + 1) % 4]])), ghostLine);
  headGroup.add(skull, cone);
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
  // The worker's tracked hand (the claw and worker's-hand styles): a cool grey tracking skeleton, not a skin tone.
  const HAND = 0xb9c0c8, handMat = clay(HAND), palmSkin = clay(HAND, 0.55);
  palmSkin.side = THREE.DoubleSide;
  const solid = [skin, handMat, palmSkin, steel, servo];  // see-through in first person, so the photo's hands show under them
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
    const fingers = FINGER_BONES.map(() => tube(0.0085, 0.0075, handMat));
    const knuckles = Array.from({ length: 21 }, () => ball(0.0095, handMat));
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
  let showHands = false;  // true: also the claws and grippers each hand sets (the hands themselves are always drawn)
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
    // The hand links (Wuji hands; older twins: YS grippers) from the twin's GLB; without it the arms are drawn without them.
    const tool = R.hand || R.gripper;
    const grip = tool?.glb ? await load(`/files/worker-twins/${jobId}/${encodeURIComponent(tool.glb)}`).catch(() => null) : null;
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
    // The gripper style on a hand twin: the same arm solved for the YS gripper (samples[].<side>.t2_gripper), its gripper
    // links from the twin's second GLB, its arm links copies of the hand set's.
    const gtool = R.hand && R.gripper?.glb && R.gripper.bodies
      ? await load(`/files/worker-twins/${jobId}/${encodeURIComponent(R.gripper.glb)}`).catch(() => null) : null;
    const gripArms = gtool && Object.fromEntries(["left", "right"].map((side) => [side, R.gripper.bodies.map((name) => {
      let node = gtool.scene.getObjectByName(`${side}_${name}`);
      if (node) {
        node.removeFromParent();
        node.traverse((m) => { if (m.isMesh && m.geometry.hasAttribute("color")) m.material = shade; });
        node.updateMatrix();
      } else {
        const source = arms[side][names.indexOf(name)];
        node = source ? source.clone() : null;
      }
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
    Object.assign(robot, { body, upper, inner, shoulders, arms, gripArms, armGroup, gripperAt: names.indexOf("augur_gripper"), headNodes: onNeck ? headNodes : null });
    // Held dishes and the counter / rack / sink (twin_held.py): synthetic stand-ins for the third-person view only, in the
    // arm group's own frame (robot units); each object's GLB is in metres, so it is scaled back by the robot's scale.
    const held = twin.held_objects, pose7 = (p) => Array.isArray(p) && p.length === 7 && p.every(Number.isFinite) && p.slice(3).some((x) => x !== 0);
    if (held && Array.isArray(held.objects)) {
      const unit = 1 / (held.units_scale || scale);
      const propMat = new THREE.MeshStandardMaterial({ color: 0x5b6067, roughness: 0.85, metalness: 0.05 });
      // props[2i] (pick place) and props[2i + 1] (put place) belong to objects[i]: shown only while it is
      // ponytail: props off: the arm passes through these guessed boxes on most samples; back on when twin_held checks arm clearance
      robot.props = [].map((x, i) => ({ x, show: held.objects[Math.floor(i / 2)]?.show_s }))
        .filter(({ x, show }) => pose7(x.pose) && x.size_m?.length === 3 && show?.length === 2).map(({ x, show }) => {
        const m = new THREE.Mesh(new THREE.BoxGeometry(...x.size_m), propMat);
        m.userData.show = show;
        setPose(m, x.pose);
        m.visible = false;
        armGroup.add(m);
        return m;
      });
      robot.held = (await Promise.all(held.objects.filter((o) => o.glb && (o.side === "left" || o.side === "right") && Number.isInteger(o.hand_link)
        && pose7(o.rest_before) && pose7(o.rest_after) && pose7(o.in_hand) && o.release_s >= o.grasp_s && o.show_s?.length === 2)
        .map(async (o) => {
          const g = await load(o.glb).catch(() => null);
          if (!g) return null;
          const holder = new THREE.Group();
          g.scene.scale.setScalar(unit);
          holder.add(g.scene);
          holder.visible = false;
          armGroup.add(holder);
          const p = o.in_hand, inHand = new THREE.Matrix4().compose(new THREE.Vector3(p[0], p[1], p[2]), new THREE.Quaternion(p[3], p[4], p[5], p[6]).normalize(), new THREE.Vector3(1, 1, 1));
          return { o, holder, inHand };
        }))).filter(Boolean);
      heldAt = NaN;
    }
    body.visible = mode === "third";
    seeThrough();  // the robot's material joined after the view was picked
    if (samples[showing]) show(showing);
  })().catch(() => {});  // no robot model here: keep the clay figure
  // Photo with the 2D joints (raw photo pixels), and the photos fetched on demand.
  const photo = h("canvas", { width: W, height: H, style: "width:100%;height:auto;display:block;border-radius:8px;background:#000",
    role: "img", "aria-label": "Glasses photo nearest this moment, with the 2D hand joints drawn on it" });
  const photoNote = h("p", { class: "hint" });
  const images = new Map(), clips = new Map(), urls = [];
  const root = twin.source?.photo_root, tracked = Boolean(twin.source?.hands?.counts);  // hands tracked on the video by a hand model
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
      // display_file (twin_video.py): the same frames with a keyframe table, so seeks land on the frame asked for; the
      // capture's own file if that copy is gone or will not play
      const seg = twin.source.video[i];
      const load = (url) => fetchBlob({ url }, undefined, loading).then((blob) => new Promise((ok, bad) => {
        const v = document.createElement("video"), src = URL.createObjectURL(blob);
        urls.push(src);
        Object.assign(v, { muted: true, preload: "auto", playsInline: true });
        v.onloadeddata = () => ok(v);
        v.onerror = () => bad(new Error("this browser can't play the saved video"));
        v.src = src;
      }));
      clips.set(i, seg.display_file ? load(seg.display_file).catch(() => load(fileUrl(seg.file)).then((v) => {
        photoNote.dataset.fallback = "the seekable copy did not load: paused pictures may be up to a few seconds off";
        return v;
      })) : load(fileUrl(seg.file)));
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
  function joints2d(g, s) {
    for (const side of ["left", "right"]) {
      const uv = s[side]?.joints_2d;
      if (!uv) continue;
      g.strokeStyle = g.fillStyle = SIDES[side];
      g.lineWidth = 3;
      for (const [a, b] of BONES) if (uv[a] && uv[b]) { g.beginPath(); g.moveTo(uv[a][0], uv[a][1]); g.lineTo(uv[b][0], uv[b][1]); g.stroke(); }
      for (const p of uv) if (p) { g.beginPath(); g.arc(p[0], p[1], 5, 0, 2 * Math.PI); g.fill(); }
    }
  }
  // Real time: when the twin has one saved video and every sample is one of its pictures, the video plays by itself
  // (at the chosen speed) and is the clock; the 3D follows it, the inset is the video with the 2D joints over it, and
  // first person draws it behind the 3D. Twin time = video time + offset (the twin's clock is the video's, stalls and all).
  const liveSeg = tracked && twin.source?.video?.length === 1 && samples.length && samples.every((x) => x.photo?.video === 0) ? 0 : null;
  const live = { v: null, offset: liveSeg === null ? 0 : samples[0].t - samples[0].photo.t_s, drawn: -1 };
  const overlay = h("canvas", { width: W, height: H, style: "position:absolute;inset:0;width:100%;height:100%;pointer-events:none" });
  const photoBox = h("div", { style: "position:relative" }, photo);
  if (liveSeg !== null && root) {
    clip(liveSeg).then((v) => {
      Object.assign(v.style, { width: "100%", height: "auto", display: "block", borderRadius: "8px", background: "#000" });
      v.playbackRate = speed;
      v.currentTime = Math.max(0, t - live.offset);
      photoBox.replaceChildren(v, overlay);
      live.v = v;
      // The picture on screen is the clock: after a seek Chrome can show a frame up to ~2.6 s past currentTime on this
      // capture's variable-rate video (measured 2026-11-22), so the twin follows each presented frame's own time.
      if (v.requestVideoFrameCallback) {
        const onFrame = (now, m) => { live.media = m.mediaTime; dirty = true; v.requestVideoFrameCallback(onFrame); };  // Chrome presents a seek's frame while seeking is still true
        v.requestVideoFrameCallback(onFrame);
      }
      photoNote.textContent = `The glasses' video, playing in real time; the 3D follows it. Dots: ${tracked ? "the hand model's" : "Vision's"} 2D joints of each hand placed in 3D.${photoNote.dataset.fallback ? ` Note: ${photoNote.dataset.fallback}.` : ""}`;
      if (playing) v.play().catch(() => {});
      if (samples[showing]) drawPhoto(samples[showing]);
    }).catch(() => {});  // no video here: the pictures are drawn one by one as before
  }
  async function drawPhoto(s) {
    if (live.v) {  // the video plays by itself: only this moment's 2D joints, over it
      const o = overlay.getContext("2d");
      o.clearRect(0, 0, W, H);
      joints2d(o, s);
      return;
    }
    const g = photo.getContext("2d");
    const joints = () => joints2d(g, s);
    if (!root || !s.photo) {
      g.fillStyle = "#000"; g.fillRect(0, 0, W, H); joints();
      photoNote.textContent = "No photos stored with this twin; the joints are drawn on black.";
      return;
    }
    const far = s.photo.dt_s > 0.5;
    const note = s.photo.video != null
      ? `Video frame ${s.photo.frame_id}: the picture these 2D joints came from. Dots: ${tracked ? "the hand model's" : "Vision's"} 2D joints of the hands placed in 3D (measured)${["left", "right"].some((x) => s[x]?.source === "interpolated") ? "; a hand without dots here is interpolated across a short gap" : ""}${["left", "right"].some((x) => s[x]?.source === "predicted") ? "; a predicted hand (hidden or out of view) is a guess, not seen" : ""}.`
      : far ? `No photo within 0.5 s: this is the nearest, ${s.photo.dt_s.toFixed(1)} s away, so the joints (from this moment) may miss the hands.`
        : `Photo ${s.photo.dt_s.toFixed(2)} s from this hand sample. Dots: Vision's 2D joints of the hands placed in 3D (measured).`;
    photoNote.textContent = note;
    try {
      const im = await pictureFor(s.photo);
      if (!im || live.v || samples[showing] !== s) return;
      photoNote.textContent = note;  // replaces a "Loading the video" note
      g.drawImage(im, 0, 0, W, H);
      backdrop.getContext("2d").drawImage(im, 0, 0, W, H);
      dirty = true;
    } catch (e) { g.fillStyle = "#000"; g.fillRect(0, 0, W, H); photoNote.textContent = `Couldn't load the photo: ${e.message}`; }
    joints();
  }

  // This style's robot answer for a hand: the gripper copy, the main one (Wuji hands; older twins: YS grippers), or none.
  function answer(d) {
    if (!d) return null;
    if (style === "gripper" && twin.robot?.hand) return robot.gripArms ? d.t2_gripper : null;
    return (style === "hand" || style === "gripper") && robot.arms ? d.t2 : null;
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
      robot.upper.rotation.y = THREE.MathUtils.degToRad(s.t2_head?.yaw_deg || 0);  // torso follow: turned toward the hands (+ = left)
      robot.body.updateMatrixWorld(true);
    }
    for (const side of ["left", "right"]) {
      // The style picks the robot's arm set and its answer: the twin's main one (Wuji hands; older twins: YS grippers),
      // the gripper copy (hand twins only), or none (claw, human: the worker's own arm chain).
      const d = s[side], p = parts[side], useGrip = style === "gripper" && robot.gripArms;
      const t2 = answer(d);
      const set = useGrip ? robot.gripArms : robot.arms, other = useGrip ? robot.arms : robot.gripArms;
      p.group.visible = Boolean(d);
      other?.[side].forEach((node) => { if (node) node.visible = false; });
      set?.[side].forEach((node, k) => {  // the T2's own arm, posed by its IK; hidden while this hand is not seen
        if (!node) return;
        node.visible = Boolean(t2) && (mode === "third" || k >= 2);  // first person: no shoulder links right under the camera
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
      const target = t2?.target === "palm" && d.joints[9] ? v3(d.joints[9])  // hand twins: the middle knuckle, the T2 palm's target
        : d.claw ? v3(d.claw.p) : clawBaseAt.clone().addScaledVector(approach, 0.05);  // the claw's grasp point
      for (const m of [p.upper, p.fore, p.shoulder, p.elbow, p.wrist, p.link]) m.visible = !t2;  // the human-chain arm, without T2 IK
      if (t2) {  // the claw drawn from the hand is the T2's target: faint, shown when the T2 misses it or with "Hand -> claw"
        for (const m of p.clawParts) m.material = clawGhost;
        const missed = t2.reach_error_m > reachOk;
        p.claw.visible = showHands;
        p.miss.visible = missed && showHands;
        if (missed) {  // from the T2's grasp point (older twins: 6.5 cm out on Augur's gripper)
          robot.armGroup.updateMatrixWorld(true);
          const at = t2.grasp ? robot.armGroup.localToWorld(new THREE.Vector3(...t2.grasp))
            : set[side][robot.gripperAt].localToWorld(new THREE.Vector3(0, 0, 0.065));
          setLine(p.miss, [[at, target]]);
        }
      } else {
        p.claw.visible = style === "claw" || showHands;
        p.miss.visible = false;
      }
      p.hand.visible = !t2 || showHands;  // the worker's hand: in the claw and human styles, or with "Claws"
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
        node.visible = mode === "third";  // first person: the camera sits in this head, which would cover the view
      });
    }
    clock.textContent = `${s.t.toFixed(1)} s / ${end.toFixed(1)} s`;
    cursor.style.left = `${end ? (100 * s.t) / end : 0}%`;
    const task = taskAt(s.t);
    now.textContent = [...(task ? [`Task: ${task.action}`] : []), ...(policy ? [policyNote(s.t)] : []),
      describe("Left", "left", s), describe("Right", "right", s), s.head.kind === "estimated"
      ? `Head ${s.head.pitch_deg}° down, ${s.head.roll_deg}° roll (from photo lines)` : "Head assumed level (no photo gave gravity)"].join(" · ");
    drawPhoto(s);
    dirty = true;
    posedAt = NaN;  // whoever called show(), the smooth playback re-poses over it on the next frame
    heldAt = NaN;
  }

  // Timeline: play, scrub, speed; under it which samples have each hand placed (gaps stay empty).
  let t = 0, playing = false, speed = 1, mode = "third", dirty = true, last = performance.now(), idx = -1, raf = 0;
  const STALL_SKIP_S = 1.0;  // a gap between samples longer than this is a stream stall: skipped while playing
  const scrub = h("input", { type: "range", min: 0, max: end, step: 0.01, value: 0, style: "flex:1;min-width:160px", "aria-label": "Time in the recording" });
  const seek = (time) => { t = time; scrub.value = t; if (live.v) { live.media = undefined; live.v.currentTime = Math.max(0, t - live.offset) + 0.005; } };
  scrub.addEventListener("input", () => seek(Number(scrub.value)));
  const clock = h("span", { class: "mono", style: "font-size:13px;min-width:120px" });
  const play = h("button", { type: "button", "aria-pressed": "false", onclick: () => {
    playing = !playing;
    if (live.v) { if (playing) live.v.play().catch(() => {}); else { live.v.pause(); if (live.media === undefined && samples[idx]) seek(samples[idx].t); } }
    play.textContent = playing ? "Pause" : "Play";
    play.setAttribute("aria-pressed", String(playing));
    wake();
  } }, "Play");
  const pace = h("select", { "aria-label": "Playback speed", style: "width:auto", onchange: () => { speed = Number(pace.value); if (live.v) live.v.playbackRate = speed; } },
    [0.25, 0.5, 1, 2, 4].map((x) => h("option", { value: x, selected: x === 1 }, `${x}x`)));
  // First person draws the robot see-through over the video; how much is the viewer's choice (shown in first person only).
  let ghost = 0.45;
  function seeThrough() {
    const on = mode === "first";
    for (const m of solid) Object.assign(m, { transparent: on && ghost < 1, opacity: on ? ghost : 1, depthWrite: !on || ghost >= 1, needsUpdate: true });
    fade.hidden = !on;
    dirty = true;
  }
  // Worker-size hand (playback.t2_scaled): the Wuji hand drawn at the worker's hand size, so knuckles line up in first person.
  // On by default when the palm is scaled too (robot.ik_solver.retarget "wrist": the robot's wrist on the worker's, so only
  // the worker-size hand puts the knuckles on the worker's knuckles).
  // link_scale[6]: one number, or the palm's [x, y, z] in its own frame.
  let workerHand = ["left", "right"].some((s) => [].concat(twin.playback?.t2_scaled?.[s]?.link_scale?.[6] ?? []).some((v) => v !== 1));
  const sizeButton = twin.playback?.t2_scaled ? h("button", { type: "button", "aria-pressed": String(workerHand),
    title: "Draw the robot hand at the worker's hand size (display only, not the robot's real size)",
    onclick: () => { workerHand = !workerHand; sizeButton.setAttribute("aria-pressed", String(workerHand)); posedAt = NaN; heldAt = NaN; dirty = true; } }, "Worker-size hand") : null;
  const fade = h("input", { type: "range", min: 0.2, max: 1, step: 0.05, value: ghost, hidden: true, style: "width:90px",
    "aria-label": "Robot opacity over the video", title: "Robot opacity over the video",
    oninput: () => { ghost = Number(fade.value); seeThrough(); } });
  const views = [["third", "Third person"], ["first", "First person"]].map(([id, label]) => h("button", { type: "button", "aria-pressed": String(id === mode),
    title: id === "first" ? "From the glasses, over the photo: the hands should land on the hands in the photo" : "Orbit around the worker", onclick: (ev) => {
      mode = id;
      box.classList.toggle("twin-first", mode === "first");
      for (const b of views) b.setAttribute("aria-pressed", String(b === ev.currentTarget));
      headGroup.visible = grid.visible = contact.visible = mode === "third";  // the arms, claws and hands stay
      figure.visible = mode === "third" && !robot.body;
      if (robot.body) robot.body.visible = mode === "third";
      seeThrough();
      controls.enabled = mode === "third";
      renderer.setClearColor(0x0c0d0e, mode === "third" ? 1 : 0);
      backdrop.hidden = mode !== "first";
      if (samples[showing]) { show(showing); drawPhoto(samples[showing]); }
      fit();
    } }, label));
  const strip = h("canvas", { width: 1000, height: 16, style: "width:100%;height:16px;display:block;background:#131517;border-radius:4px",
    role: "img", "aria-label": "When each hand is placed: top copper left, bottom blue right; faint where predicted, gaps are empty" });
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
    if (d.source === "predicted") return `${label}: predicted (hidden or out of view; ${d.predicted_s} s from a seen hand, ${d.predicted_how === "bridge" ? "bridged" : "coasting"}), not seen`;
    const missing = Object.keys(d.fingers_missing || {});
    const t2 = answer(d), axes = t2 && t2.approach_error_deg !== undefined ? ` (${t2.target === "palm" ? "palm" : "claw"} axes ${Math.round(Math.max(t2.approach_error_deg, t2.closing_error_deg ?? 0))}° off)` : "";
    const reach = t2 ? `${t2.reach_error_m > reachOk ? `, T2 ${Math.round(t2.reach_error_m * 100)} cm short` : ", T2 reaches it"}${axes}`
      + (t2.gap_m !== undefined ? `, gripper ${Math.round(t2.gap_m * 1000)} mm` : "") : "";
    return `${label}: ${d.claw ? `claw ${Math.round(d.claw.width_m * 1000)} mm open` : "claw opening unknown (pale)"}${reach}, ${5 - missing.length} of 5 fingers${missing.length ? ` (no ${missing.join(", ")})` : ""}${d.reach_ok ? "" : ", wrist beyond the arm's reach"}`;
  };
  {
    const g = strip.getContext("2d");
    for (const s of samples) {
      const x = end ? Math.floor((s.t / end) * 999) : 0;
      for (const [side, y] of [["left", 1], ["right", 9]]) {
        if (!s[side]) continue;
        g.globalAlpha = s[side].source === "predicted" ? 0.3 : 1;  // predicted: faint, never shown as seen
        g.fillStyle = SIDES[side];
        g.fillRect(x, y, 2, 6);
      }
      g.globalAlpha = 1;
    }
  }
  // Task tags (task_segments.json beside the twin, augur.task-segments.v1): one band per labelled segment under the hand
  // strip, pick-and-place segments brighter; the segment at the cursor is named in the moment line.
  let segments = [];
  const taskAt = (time) => segments.find((x) => time >= x.start_s && time <= x.end_s) || null;
  const tags = h("canvas", { width: 1000, height: 12, hidden: true, style: "width:100%;height:12px;display:block;margin-top:3px;background:#131517;border-radius:4px",
    role: "img", "aria-label": "Task tags: one band per labelled task segment" });
  tags.addEventListener("pointermove", (ev) => {
    const r = tags.getBoundingClientRect(), x = taskAt(((ev.clientX - r.left) / r.width) * end);
    tags.title = x ? `${x.start_s.toFixed(1)}–${x.end_s.toFixed(1)} s: ${x.action}` : "";
  });
  tags.addEventListener("click", (ev) => { const r = tags.getBoundingClientRect(); seek(((ev.clientX - r.left) / r.width) * end); });
  // Segment times are video seconds (photo.t_s of the first video, as twin_train.step_at reads them): mapped to twin time
  // through the samples that have one, linear between them and held past the ends.
  const vt = samples.filter((x) => (x.photo?.video ?? 0) === 0 && Number.isFinite(x.photo?.t_s)).map((x) => [x.photo.t_s, x.t]).sort((a, b) => a[0] - b[0]);
  const fromVideo = (v) => {
    if (!vt.length) return v;
    if (v <= vt[0][0]) return vt[0][1] - (vt[0][0] - v);
    if (v >= vt.at(-1)[0]) return vt.at(-1)[1] + (v - vt.at(-1)[0]);
    let lo = 0, hi = vt.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (vt[mid][0] <= v) lo = mid; else hi = mid; }
    const [a, b] = [vt[lo], vt[hi]];
    return b[0] > a[0] ? a[1] + ((v - a[0]) / (b[0] - a[0])) * (b[1] - a[1]) : a[1];
  };
  api(`/files/worker-twins/${jobId}/task_segments.json`).then((r) => r.json()).then((doc) => {
    segments = (doc.segments || []).filter((x) => Number.isFinite(x.start_s) && Number.isFinite(x.end_s) && x.end_s > x.start_s && x.action)
      .map((x) => ({ ...x, start_s: fromVideo(x.start_s), end_s: fromVideo(x.end_s) }));
    if (!segments.length || !end) return;
    const g = tags.getContext("2d");
    segments.forEach((x, i) => {
      g.fillStyle = /pick|place|carr|put|set (it|on|down)|move/i.test(x.action) ? "#e0a458" : i % 2 ? "#5d6f86" : "#7b8ea8";
      g.fillRect(Math.floor((x.start_s / end) * 1000), 1, Math.max(2, Math.round(((x.end_s - x.start_s) / end) * 1000) - 1), 10);
    });
    tags.hidden = false;
    if (samples[showing]) show(showing);
  }).catch(() => {});
  // Robot source: the twin's own answers, or a trained policy played over this twin (twin_play.py: the policy acting
  // closed loop in the training sim, posed on this twin's T2; listed from twin_train jobs whose status.play names this twin).
  // The policy's track replaces the twin's own only in the robot-hands style at the robot's size (it is the Wuji hand's
  // links); in any other style, or with the worker-size hand, the twin's own arms are drawn and the moment line says so.
  let policy = null;
  const policyShown = () => Boolean(policy) && style === "hand" && !workerHand;
  const policyNote = (time) => policyShown()
    ? `Robot: policy ${policy.job.slice(0, 8)} (${policy.doc.controller.toUpperCase()} in simulation, ${policy.sides.join(" and ")} arm${policy.sides.length > 1 ? "s" : ""}${
      policy.doc.trained_on && policy.doc.trained_on !== jobId ? `, trained on twin build ${policy.doc.trained_on.slice(0, 8)}` : ""}${
      (policy.doc.held_out_s || []).some(([a, b]) => time >= a && time <= b) ? ", held-out stretch: never trained on" : ""})`
    : `Robot: the twin's own arms (policy ${policy.job.slice(0, 8)} drives the robot-hands style at robot size only)`;
  const policies = () => storeJobs().filter((j) => j.kind === "twin_train" && j.state === "complete" && j.status?.play?.[jobId]);
  const drop = (message) => { policy = null; if (message) now.textContent = message; posedAt = NaN; if (samples[showing]) show(showing); };
  const sourceSelect = h("select", { "aria-label": "What moves the robot", style: "width:auto", hidden: true, onchange: async () => {
    const id = sourceSelect.value;
    if (!pb || !id) return drop();
    const job = policies().find((j) => j.job_id === id);
    try {
      if (!job) throw new Error("no longer listed");
      const doc = await (await api(`/files/twin-train/${id}/${job.status.play[jobId]}`)).json();
      if (sourceSelect.value !== id) return;  // another choice was made while this one loaded
      const same = full(doc.t) && doc.t.every((x, i) => Math.abs(x - samples[i].t) <= 1e-3);
      const sides = ["left", "right"].filter((s) => full(doc.t2?.[s]?.bodies));
      if (!same || !sides.length) throw new Error("not this twin's samples");
      // a side the play lacks keeps the twin's own track (named in the moment line)
      policy = { job: id, doc, sides, track: Object.fromEntries(["left", "right"].map((s) => [s, sides.includes(s) ? { bodies: doc.t2[s].bodies } : pb.t2?.[s]]).filter(([, v]) => v)) };
      if (style !== "hand" && twin.robot?.hand) { style = "hand"; styleSelect.value = "hand"; }
      if (workerHand && sizeButton) sizeButton.click();  // the policy is drawn at the robot's own size
      posedAt = NaN;
      if (samples[showing]) show(showing);
    } catch (error) {
      if (sourceSelect.value !== id) return;
      sourceSelect.value = "";
      drop(`Policy ${id.slice(0, 8)} could not be loaded: ${error.message}`);
    }
  } });
  function sourceOptions() {
    const list = policies();
    sourceSelect.hidden = !list.length || !pb;
    const ids = list.map((j) => j.job_id).join();
    if (ids === sourceSelect.dataset.ids) return;  // unchanged: an open dropdown is left alone on every store poll
    sourceSelect.dataset.ids = ids;
    const keep = sourceSelect.value;
    sourceSelect.replaceChildren(h("option", { value: "" }, "Twin's own arms"),
      ...list.map((j) => h("option", { value: j.job_id }, `Policy ${j.job_id.slice(0, 8)}${j.status.compute?.gpu ? ` (${j.status.compute.gpu})` : ""}`)));
    sourceSelect.value = list.some((j) => j.job_id === keep) ? keep : "";
    if (policy && sourceSelect.value !== policy.job) drop();  // its job left the list: back to the twin's own arms
  }
  renderer.setClearColor(0x0c0d0e, 1);
  // First person draws the 3D over the sample's own picture (the backdrop), which must keep the picture's shape.
  const backdrop = h("canvas", { width: W, height: H, hidden: true, style: "position:absolute;inset:0;width:100%;height:100%" });
  const view3d = h("div", { style: "position:relative;flex:none;background:#0c0d0e" }, backdrop, renderer.domElement);
  const stage = h("div", { class: "twin-stage" }, view3d);
  const inset = h("div", { class: "twin-inset" }, photoBox, photoNote);
  const handsButton = h("button", { type: "button", "aria-pressed": "false",
    title: "Also show the claw each hand sets (between the thumb and index tips, opened by their gap), the T2's misses, and on older twins its grippers", onclick: () => {
    showHands = !showHands;
    handsButton.setAttribute("aria-pressed", String(showHands));
    if (samples[showing]) show(showing);
  } }, "Claws");
  // End-effector style: what the robot ends in, from what this twin holds.
  let style = twin.robot?.hand ? "hand" : twin.robot?.model ? "gripper" : "human";
  function styleOptions() {
    // A robot style is offered from what the twin holds; without the robot model here it draws the worker's arm instead.
    const have = [["hand", "Robot hands (Wuji)", Boolean(twin.robot?.hand)],
      ["gripper", "Robot grippers (YS)", Boolean(twin.robot?.gripper?.glb || (twin.robot?.model && !twin.robot.hand))],
      ["claw", "Augur claw", true], ["human", "Worker's hand", true]].filter((x) => x[2]);
    if (!have.some((x) => x[0] === style)) style = have[0][0];
    return have.map(([id, label]) => h("option", { value: id, selected: id === style }, label));
  }
  const styleSelect = h("select", { "aria-label": "What the arms end in", style: "width:auto", onchange: () => {
    style = styleSelect.value;
    if (samples[showing]) show(showing);
  } }, styleOptions());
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
  // Present: the clean view for showing the twin (no measurement captions; the controls fade while it plays).
  let presenting = false, idleTimer = 0;
  const caption = h("p", { class: "twin-caption" }, twin.synthetic ? "Synthetic worker twin" : twin.robot?.model || twin.robot?.hand ? "Booster T2 following a worker's arms and hands, retargeted from first-person glasses video" : "Worker twin from first-person glasses video");
  function wake() {
    box.classList.remove("twin-idle");
    clearTimeout(idleTimer);
    if (presenting) idleTimer = setTimeout(() => { if (playing) box.classList.add("twin-idle"); }, 2500);
  }
  const presentButton = h("button", { type: "button", "aria-pressed": "false", title: "Presentation view: no measurement captions; the controls fade while playing (P)",
    onclick: () => { presenting = !presenting; box.classList.toggle("twin-present", presenting); presentButton.setAttribute("aria-pressed", String(presenting)); wake(); } }, "Present");
  // Best clip: loop the stretch twin_playback.py ranked first (both hands seen, reaching, smooth).
  const best = (Array.isArray(twin.playback?.demo_windows) ? twin.playback.demo_windows : []).find((w) => Number.isFinite(w?.start_s) && Number.isFinite(w?.end_s) && w.end_s > w.start_s);
  let loop = null;
  const clipButton = best ? h("button", { type: "button", "aria-pressed": "false", title: `Loop ${best.start_s.toFixed(1)}–${best.end_s.toFixed(1)} s, the cleanest stretch`,
    onclick: () => {
      loop = loop ? null : { a: best.start_s, b: best.end_s };
      clipButton.setAttribute("aria-pressed", String(Boolean(loop)));
      if (loop) seek(loop.a);
    } }, "Best clip") : null;
  const box = h("div", { class: "twin-box", tabindex: "0", "aria-label": "Worker twin viewer: Space plays or pauses, the arrow keys step one hand sample, F toggles full screen, P the presentation view" },
    stage, now, caption, inset,
    h("div", { class: "twin-bar" }, h("div", { class: "row" }, play, scrub, clock, pace, ...views, fade, sizeButton, styleSelect, sourceSelect, handsButton, photoButton, clipButton, presentButton, fullButton),
      h("div", { style: "position:relative;margin-top:6px" }, strip, tags, cursor)));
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
    wake();
    if (ev.key === "Escape" && box.classList.contains("twin-max")) return setMax(false);
    if (ev.target !== box || !samples.length) return;
    if (ev.key === " ") { ev.preventDefault(); play.click(); }
    else if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") {
      ev.preventDefault();
      if (playing) play.click();
      seek(samples[Math.min(samples.length - 1, Math.max(0, idx + (ev.key === "ArrowRight" ? 1 : -1)))].t);
    } else if (ev.key === "f" || ev.key === "F") fullButton.click();
    else if (ev.key === "p" || ev.key === "P") presentButton.click();
  });
  box.addEventListener("pointermove", wake);
  box.addEventListener("pointerdown", wake);
  controls.addEventListener("change", () => { dirty = true; });

  const indexAt = (time) => {
    let lo = 0, hi = samples.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (samples[mid].t <= time) lo = mid; else hi = mid - 1; }
    return lo;
  };
  // Smooth playback (twin_playback.py, display only): the T2's arms, trunk and head eased between samples at the
  // screen's rate, always shown (gaps filled and eased to rest there). Without it the arms step from sample to sample.
  // A malformed block is dropped part by part (a throw here would stop every frame), never half-applied.
  const full = (x) => Array.isArray(x) && x.length === samples.length && x.every((v) => v != null);
  const pb = (() => {
    const raw = twin.playback;
    if (!raw || !full(raw.t)) return null;
    const head = raw.t2_head && full(raw.t2_head.lean_deg) && full(raw.t2_head.yaw_deg) ? raw.t2_head : null;
    const arms = (track) => track && Object.fromEntries(["left", "right"].filter((s) => full(track[s]?.bodies)).map((s) => [s, track[s]]));
    const scaled = raw.t2_scaled && arms(raw.t2_scaled);  // the hand drawn at the worker's size (display only)
    if (scaled) for (const s of Object.keys(scaled)) if (!Array.isArray(raw.t2_scaled[s].link_scale)) delete scaled[s];
    return { head, headBodies: head && full(head.bodies) ? head.bodies : null, t2: arms(raw.t2), t2_gripper: arms(raw.t2_gripper), scaled: scaled && Object.keys(scaled).length ? scaled : null };
  })();
  sourceOptions();  // after pb: the policy select needs the smooth playback it swaps a track of
  const qa = new THREE.Quaternion(), qb = new THREE.Quaternion();
  const mix = (a, b, f) => a + (b - a) * f;
  function blend(nodes, A, B, f, visible) {
    nodes.forEach((node, k) => {
      if (!node || !A?.[k] || !B?.[k]) return;  // a missing link keeps what show() set
      node.visible = visible(k);
      const a = A[k], b = B[k];
      node.position.set(mix(a[0], b[0], f), mix(a[1], b[1], f), mix(a[2], b[2], f));
      node.quaternion.copy(qa.set(a[3], a[4], a[5], a[6])).slerp(qb.set(b[3], b[4], b[5], b[6]), f);
    });
  }
  let posedAt = NaN, posedFor = "";
  function posePlayback(time) {
    const key = `${style}|${mode}|${workerHand}`;
    if (time === posedAt && key === posedFor) return;
    posedAt = time; posedFor = key;
    const i = indexAt(time), j = Math.min(i + 1, samples.length - 1);
    // First person: the pose of the picture on screen, changing with it (easing inside a frame would run ahead of it).
    const gap = samples[j].t - samples[i].t, f = mode === "first" || !(gap > 0) ? 0 : Math.min(1, Math.max(0, (time - samples[i].t) / gap));
    // The arm set and track as answer() picks them: a hand twin's gripper style needs its gripper arms.
    const useGrip = style === "gripper" && Boolean(twin.robot?.hand);
    const set = useGrip ? robot.gripArms : (style === "hand" || style === "gripper") ? robot.arms : null;
    // A policy drives the robot hands style only (its track is the Wuji hand's links, at the robot's own size).
    const track = set ? (policyShown() ? policy.track : useGrip ? pb.t2_gripper : workerHand && pb.scaled ? pb.scaled : pb.t2) : null;
    if (!track) return;  // claw / human styles, or no track for this style: show() keeps the sample's pose
    const head = pb.head;
    if (robot.body && head) {
      robot.upper.rotation.z = -THREE.MathUtils.degToRad(mix(head.lean_deg[i], head.lean_deg[j], f));
      robot.upper.rotation.y = THREE.MathUtils.degToRad(mix(head.yaw_deg[i], head.yaw_deg[j], f));
      robot.body.updateMatrixWorld(true);
    }
    for (const side of ["left", "right"]) {
      const tr = track === pb.scaled && !track[side] ? pb.t2 : track;  // a side without a scaled track keeps the normal one
      if (!tr?.[side] || !set[side]) continue;
      blend(set[side], tr[side].bodies[i], tr[side].bodies[j], f, (k) => mode === "third" || k >= 2);
      const ls = tr === pb.scaled ? tr[side].link_scale : null;  // worker-size hand: each link's own scale
      set[side].forEach((node, k) => {
        if (!node) return;
        const v = ls?.[k];  // a number, or [x, y, z] in the link's own frame (the palm)
        if (Array.isArray(v) && v.length === 3 && v.every(Number.isFinite)) node.scale.set(v[0], v[1], v[2]);
        else node.scale.setScalar(Number.isFinite(v) ? v : 1);
      });
      const p = parts[side];  // the T2 arm stands for this side throughout: no worker arm chain beside it
      for (const m of [p.upper, p.fore, p.shoulder, p.elbow, p.wrist, p.link]) m.visible = false;
    }
    if (robot.headNodes && pb.headBodies) blend(robot.headNodes, pb.headBodies[i], pb.headBodies[j], f, () => mode === "third");
    dirty = true;
  }
  function setPose(obj, p) {
    obj.position.set(p[0], p[1], p[2]);
    obj.quaternion.set(p[3], p[4], p[5], p[6]).normalize();
  }
  // A held object's own per-sample pose while held (twin_held.py "track"), eased like the arms; false when it has none here.
  const tq = new THREE.Quaternion();
  function poseTrack(obj, track, time) {
    const poses = track?.poses, k0 = track?.start_index;
    if (!Array.isArray(poses) || !Number.isInteger(k0)) return false;
    const i = indexAt(time), j = Math.min(i + 1, samples.length - 1), a = poses[i - k0], b = poses[j - k0] || a;
    if (!a?.every?.(Number.isFinite) || a.length !== 7 || !b?.every?.(Number.isFinite) || b.length !== 7) return false;
    const gap = samples[j].t - samples[i].t, f = mode === "first" || !(gap > 0) ? 0 : Math.min(1, Math.max(0, (time - samples[i].t) / gap));
    obj.position.set(mix(a[0], b[0], f), mix(a[1], b[1], f), mix(a[2], b[2], f));
    obj.quaternion.set(a[3], a[4], a[5], a[6]).normalize().slerp(tq.set(b[3], b[4], b[5], b[6]).normalize(), f);
    return true;
  }
  // Held objects: before the grasp at their pick place, in the robot hand while held, at the place after the release.
  let heldAt = NaN, heldFor = "";
  const SHOW_HELD = false;
  const linkM = new THREE.Matrix4(), unitV = new THREE.Vector3(1, 1, 1), scratch = new THREE.Vector3();
  function poseHeld(time) {
    const key = `${style}|${mode}`;
    if (time === heldAt && key === heldFor) return;
    heldAt = time; heldFor = key;
    const third = mode === "third";
    for (const m of robot.props || []) m.visible = third && style === "hand" && time >= m.userData.show[0] && time <= m.userData.show[1];
    const useGrip = style === "gripper" && Boolean(twin.robot?.hand);
    const set = useGrip ? robot.gripArms : (style === "hand" || style === "gripper") ? robot.arms : null;
    for (const { o, holder, inHand } of robot.held) {
      const link = set?.[o.side]?.[o.hand_link];
      // ponytail: dishes hidden (user's call 2026-11-23); the fingers still close on them (twin_playback). Back on: SHOW_HELD.
      holder.visible = Boolean(SHOW_HELD && third && style === "hand" && link && time >= o.show_s[0] && time <= o.show_s[1]);  // hand_link indexes the Wuji set
      if (!holder.visible) continue;
      if (time < o.grasp_s) setPose(holder, o.rest_before);
      else if (time > o.release_s) setPose(holder, o.rest_after);
      else if (!poseTrack(holder, o.track, time)) linkM.compose(link.position, link.quaternion, unitV).multiply(inHand).decompose(holder.position, holder.quaternion, scratch);
    }
    dirty = true;
  }
  function frame(now) {
    raf = requestAnimationFrame(frame);
    if (live.v) {  // the video is the clock
      if (playing && (live.v.ended || live.v.currentTime + live.offset > end + 0.5)) { seek(samples[0].t); live.v.play().catch(() => {}); }
      // the presented frame's time (requestVideoFrameCallback) where the picture is the reference, else the clock (third
      // person keeps easing between samples while playing); 0.5 ms past it so indexAt never floors to the sample before
      const pic = live.media !== undefined && (mode === "first" || !playing), shown = pic ? live.media : live.v.currentTime;
      if (!live.v.seeking && (playing || pic)) { t = shown + live.offset + (pic ? 5e-4 : 0); scrub.value = t; }
      if (mode === "first" && !live.v.seeking && shown !== live.drawn && live.v.readyState >= 2) {
        backdrop.getContext("2d").drawImage(live.v, 0, 0, W, H);
        live.drawn = shown;
        dirty = true;
      }
    } else if (playing) { t += ((now - last) / 1000) * speed; if (t > end) t = 0; scrub.value = t; }
    last = now;
    if (playing && loop && (t > loop.b || t < loop.a - 0.25)) seek(loop.a);  // Best clip: round again
    // Stream stalls (the glasses' video reconnects every ~29 s and sends nothing for ~5 s: no picture, no hands): while
    // playing, jump to the next sample instead of holding a frozen picture (2026-11-23, user). Scrubbing still shows them.
    if (playing && !live.v?.seeking) {  // the clock, not t: first person holds t on the frozen frame through a stall
      const tc = live.v ? live.v.currentTime + live.offset : t, k = indexAt(tc), nx = samples[k + 1];
      if (nx && nx.t - samples[k].t > STALL_SKIP_S && tc > samples[k].t + 0.1) seek(nx.t);
    }
    const i = indexAt(t);
    if (i !== idx) { idx = i; show(i); }
    if (pb) posePlayback(t);
    if (robot.held) poseHeld(t);
    if (dirty) { dirty = false; renderer.render(scene, mode === "first" ? first : third); }
  }
  if (samples.length) raf = requestAnimationFrame(frame);

  const s = twin.summary || {}, lens = twin.lens;
  const node = h("div", {},
    samples.length ? null : empty("This twin has no samples: the recording has no hand records."),
    box,
    h("div", { class: "facts", style: "margin-top:10px" }, twin.compute?.rented && chip(`Rented ${twin.compute.gpu || "GPU"}`, "run", `Built on a rented ${twin.compute.gpu || "GPU"} (${twin.compute.provider || "cloud"})`), twin.synthetic ? syntheticTag() : chip("real capture", "measured", "Mentra Live glasses recording; every estimate and assumption is flagged in worker_twin.json"),
      chip("measured: 2D joints, photos", "measured"), chip(`estimated: Booster T2 arms (its own joints, by IK) and ${twin.robot?.hand ? `Wuji hands, fingers following the worker's${twin.playback?.t2_scaled ? "; Worker-size hand draws them at the worker's hand size (display only)" : ""}` : twin.robot?.gripper?.glb ? "YS grippers" : "claws"}, from the hands`, "wait"), chip(`red line (with Claws): T2 short of the hand's ${twin.robot?.hand ? "palm" : "claw"}`, "bad"),
      chip("estimated: head tilt (white cone)", "wait"), chip("assumed: the body (a Booster T2), its lean, head position", "off"), chip("assumed: level head (grey cone)", "off"),
      h("span", { class: "chip off" }, h("span", { style: `color:${SIDES.left}` }, "left"), " / ", h("span", { style: `color:${SIDES.right}` }, "right"), " sleeve")),
    h("p", { class: "hint" }, `Limits: ${twin.limits}. The posture is assumed: the neck bends first, then the trunk leans at the hips; the trunk turns with the head.`),
    h("p", { class: "hint" }, `Coverage: left hand placed in ${pct(s.left_share)} of ${s.samples} samples, right in ${pct(s.right_share)}; `,
      `longest gap ${Math.max(s.longest_gap?.left?.s || 0, s.longest_gap?.right?.s || 0).toFixed(1)} s. `,
      tracked ? `Hands tracked on every video picture (${twin.source.hands.name}): ${s.hands_tracked} seen, ${s.hands_interpolated} interpolated across gaps up to ${twin.source.hands.max_gap_filled_s} s, ${s.hands_predicted ?? 0} predicted where hidden or out of view (faint on the strip; not counted in the shares above), ${s.hands_relabelled} with the model's left/right label overruled. All five fingers come from the model's hand shape, also where a finger is hidden. Phone-only figures: ` : "Fingers left out, never guessed: ",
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
    refresh: sourceOptions,  // a policy play finished later: the page's update() lists it
    dispose() {
      cancelAnimationFrame(raf);
      live.v?.pause();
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
