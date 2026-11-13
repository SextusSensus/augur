// 3D viewers for the Augur dashboard (local/dashboard.html loads this on first use).
// Each viewer draws a downloaded file (a Blob) into `stage` and returns { reset(), level() }. The caller
// aborts `signal` on close, on a switch and after a failed load; that frees the renderer, workers and GPU
// context at once, because the same GPU runs the jobs. local/server.py ships this file in viewer.zip too.
// `scene` is reconstruction.json (or the same fields): viewer_camera {position, look_at, up, fov} and "up".
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EYE_DROP_M, nearest, pick, route, step, trackOf, waypoints } from "./walk.js";

const vec3 = (value, fallback) => Array.isArray(value) && value.length === 3 && value.every(Number.isFinite)
  && value.some(Boolean) ? value : fallback;
const fovOf = (camera) => Number.isFinite(camera?.fov) && camera.fov > 1 && camera.fov < 179 ? camera.fov : null;
const onAbort = (signal, fn) => signal.aborted ? fn() : signal.addEventListener("abort", fn, { once: true });

/** Start pose and world up. The camera's own up (viewer_camera.up) carries the phone's roll and pitch, so
 * it is never the orbit axis. World up is reconstruction.json "up" (gravity-levelled exports); without it,
 * +Y, except for older DA3 jobs, whose world is the first camera's OpenCV frame (y down): there the
 * camera's up points along -Y and so does the world's. */
export function homeOf(scene = {}) {
  const camera = scene.viewer_camera || {};
  const up = new THREE.Vector3(...vec3(scene.up, vec3(camera.up, [0, 1, 0])[1] < 0 ? [0, -1, 0] : [0, 1, 0])).normalize();
  return {
    up: up.toArray(), position: vec3(camera.position, [0, 0, 0]),
    target: vec3(camera.look_at, [0, 0, up.y < 0 ? 5 : -5]), fov: fovOf(camera),
  };
}

/** Level: no roll (camera up = world up) and the view turned to the horizon, same spot, same heading. */
function levelView(camera, controls, up) {
  const axis = new THREE.Vector3(...up);
  const offset = controls.target.clone().sub(camera.position);
  const flat = offset.clone().projectOnPlane(axis);
  camera.up.copy(axis);
  if (flat.lengthSq() > 1e-12 * offset.lengthSq()) controls.target.copy(camera.position).add(flat.setLength(offset.length()));
  controls.update();
}

/** Gaussian splats with @mkkellogg/gaussian-splats-3d. format: "spz" (Niantic SPZ, keeps the spherical
 * harmonics), "ply" (3DGS PLY) or "splat" (antimatter15, no SH). The library loads them as stored (no axis
 * flip); only its default camera up, [0, 1, 0], is replaced here by the scene's world up. shDegree: SH
 * degrees to draw (0-2, the library's maximum; GPU memory grows with it). robots ({ api, jobId }): the
 * robot simulation panel (robotPanel), dashboard only. Meshes in `threeScene` draw with the splats. */
export async function splat(stage, blob, { format, scene, signal, shDegree = 2, robots, fill }) {
  const GS = await import("@mkkellogg/gaussian-splats-3d");
  signal.throwIfAborted();
  const home = homeOf(scene);
  const root = stage.appendChild(document.createElement("div"));
  root.className = "viewer-root";
  const threeScene = new THREE.Scene();  // robot meshes; the library draws it before the splats, with depth
  const viewer = new GS.Viewer({
    rootElement: root, cameraUp: home.up, initialCameraPosition: home.position, initialCameraLookAt: home.target,
    sharedMemoryForWorkers: false,  // SharedArrayBuffer needs cross-origin isolation, which this page does not have
    gpuAcceleratedSort: false,
    antialiased: true,  // the fits are trained with the antialiased (Mip-Splatting style) 2D filter: draw them the same way
    sphericalHarmonicsDegree: format === "splat" ? 0 : shDegree,  // view-dependent colour; 0 (the default) draws only the DC term
    threeScene,
  });
  const renderer = viewer.renderer;
  renderer.domElement.inert = true;  // no floor clicks until the scene draws (a blind click would start a robot run); the panel stays usable
  // Its window key handler rolls the camera on the left/right arrows; the horizon stays level instead.
  window.removeEventListener("keydown", viewer.keyDownListener);
  for (const controls of [viewer.perspectiveControls, viewer.orthographicControls]) {
    if (controls) controls.maxPolarAngle = Math.PI - 0.1;  // its default (0.75 pi) jumps a camera looking up
  }
  const url = URL.createObjectURL(blob);  // blob: URLs have no extension, so the format is passed explicitly
  onAbort(signal, () => {
    URL.revokeObjectURL(url);
    viewer.stop();
    renderer.dispose();  // free the GPU now: dispose() below first waits for the load, which may never settle
    renderer.forceContextLoss();
    root.remove();
    viewer.removeEventHandlers();  // its window key listeners would otherwise keep the whole scene alive
    viewer.perspectiveControls?.dispose();
    viewer.orthographicControls?.dispose();
    // dispose() stops the workers, then ends with document.body.removeChild(rootElement), which throws
    // for a root inside the dialog: expected.
    viewer.dispose().catch(() => {});
  });
  // The library finishes a load in timer callbacks. An error thrown there (a malformed file) never reaches
  // addSplatScene's promise, which then hangs, so watch for it as an uncaught error from the library.
  // The robot panel mounts now, not after the splat has loaded (a big scene takes a minute): the tools must be seen at once.
  // ponytail: robots need a gravity-levelled (+Y up) world, which every current spatial job has.
  robotTools({ viewer, root, threeScene, scene, signal, robots, home });
  let onError;
  const crashed = new Promise((_, reject) => {
    onError = (event) => { if (String(event.filename).includes("gaussian-splats-3d")) reject(event.error || new Error(event.message)); };
    window.addEventListener("error", onError);
  });
  try {
    await Promise.race([crashed, viewer.addSplatScene(url, {
      format: { ply: GS.SceneFormat.Ply, spz: GS.SceneFormat.Spz }[format] ?? GS.SceneFormat.Splat,
      splatAlphaRemovalThreshold: 1, showLoadingUI: false,
    })]);
  } finally {
    window.removeEventListener("error", onError);
  }
  signal.throwIfAborted();
  URL.revokeObjectURL(url);  // the viewer holds its own copy of the splats now
  if (home.fov) { viewer.camera.fov = home.fov; viewer.camera.updateProjectionMatrix(); }
  viewer.start();
  renderer.domElement.inert = false;
  const settle = () => {
    viewer.transitioningCameraTarget = false;  // a click on a splat glides the target there
    viewer.controls.clearDampedRotation();  // leftover drag momentum would carry on past the reset
    viewer.controls.clearDampedPan();
  };
  const walk = walkMode(viewer, root, scene, home, signal, settle);
  if (fill) fillToggle({ viewer, root, GS, fill, signal });
  return {
    camera: viewer.camera, controls: viewer.controls,
    reset() {
      if (walk?.active()) return walk.reset();
      settle();
      viewer.camera.up.fromArray(home.up);
      viewer.camera.position.fromArray(home.position);
      viewer.controls.target.fromArray(home.target);
      viewer.controls.update();
      viewer.forceRenderNextFrame();
    },
    level() {
      if (walk?.active()) return walk.level();
      settle();
      levelView(viewer.camera, viewer.controls, home.up);
      viewer.forceRenderNextFrame();
    },
  };
}

const FILL_CSS = `
.fill-toggle { position: absolute; left: 16px; bottom: 64px; display: flex; gap: 8px; align-items: center; max-width: calc(100% - 32px);
  padding: 6px 10px; border-radius: 8px; border: 1px solid #5a5650; background: rgba(19, 21, 23, 0.82);
  font: 13px/1.4 system-ui, sans-serif; color: #f0f1f2; cursor: pointer; }
.fill-toggle input { width: 18px; height: 18px; margin: 0; accent-color: #d99668; }
.fill-toggle:focus-within { outline: 2px solid #d99668; outline-offset: 2px; }`;

/** The world cleaner's SYNTHETIC wall and ceiling fill (clean/scene-clean-fill.spz) as a second splat scene
 * over the clean splat: on at open and labelled as guessed, off removes it again. fill(signal) resolves to
 * its Blob (fetched once). The real capture stays scene 0; the fill is never merged into it. */
function fillToggle({ viewer, root, GS, fill, signal }) {
  const box = root.appendChild(document.createElement("label"));
  box.className = "fill-toggle";
  const input = Object.assign(document.createElement("input"), { type: "checkbox" });
  const text = document.createElement("span");
  box.append(Object.assign(document.createElement("style"), { textContent: FILL_CSS }), input, text);
  let blob = null, shown = false;
  async function set(on) {
    input.disabled = true;
    try {
      if (on && !shown) {
        text.textContent = "Synthetic fill: loading…";
        blob ??= await fill(signal);
        signal.throwIfAborted();
        const url = URL.createObjectURL(blob);
        try {
          await viewer.addSplatScene(url, { format: GS.SceneFormat.Spz, splatAlphaRemovalThreshold: 1, showLoadingUI: false });
        } finally { URL.revokeObjectURL(url); }
        shown = true;
      } else if (!on && shown) {
        await viewer.removeSplatScene(1, false);
        shown = false;
      }
      text.textContent = shown ? "Gap fill on: surfaces the LiDAR measured, colour inpainted (synthetic)" : "Gap fill off: capture only";
    } catch (error) {
      if (signal.aborted) return;
      text.textContent = `Synthetic fill failed: ${error.message}`;
    } finally {
      input.checked = shown;
      input.disabled = false;
      viewer.forceRenderNextFrame();
    }
  }
  input.onchange = () => set(input.checked);
  set(true);
}

const WALK_CSS = `
.walk-ui { position: absolute; inset: 0; pointer-events: none; font: 13px/1.4 system-ui, sans-serif; color: #f0f1f2; }
.walk-ui button { pointer-events: auto; font: inherit; color: inherit; min-height: 40px; min-width: 40px; padding: 6px 10px;
  border-radius: 8px; border: 1px solid #5a5650; background: rgba(19, 21, 23, 0.82); cursor: pointer; }
.walk-ui button[aria-pressed="true"] { border-color: #d99668; color: #d99668; }
.walk-ui button:focus-visible { outline: 2px solid #d99668; outline-offset: 2px; }
.walk-bar { position: absolute; left: 50%; bottom: 12px; transform: translateX(-50%); display: flex; flex-wrap: wrap;
  justify-content: center; gap: 6px; width: max-content; max-width: calc(100% - 32px); }
.walk-status { position: absolute; left: 16px; top: 12px; margin: 0; text-shadow: 0 1px 2px #000; }
.walk-dot { position: absolute; width: 10px; height: 10px; margin: -5px 0 0 -5px; border-radius: 50%;
  background: rgba(240, 241, 242, 0.55); box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.5); }
.walk-ui .walk-arrow { position: absolute; margin: -22px 0 0 -22px; width: 44px; height: 44px; padding: 0; border-radius: 50%;
  font-size: 20px; line-height: 1; background: rgba(19, 21, 23, 0.6); }
.walk-arrow:hover { border-color: #d99668; }`;

/** Street-View walk on the splat (walk.js has the graph): the camera stays on the capture track at eye height
 * and only moves along node edges. Drag looks (yaw/pitch about world up, no roll), a click on the floor, a
 * node dot or an arrow glides to that node, Up/W and Down/S step, Left/Right/A/D turn, the wheel zooms the
 * field of view. Off: the library's own orbit controls. Returns null when the job has no camera track. */
function walkMode(viewer, root, scene, home, signal, settle) {
  const track = trackOf(scene);
  const { nodes, sequence } = track ? waypoints(track) : { nodes: [] };
  if (nodes.length < 2) return null;
  const camera = viewer.camera, up = new THREE.Vector3(...home.up), canvas = viewer.renderer.domElement;
  const baseFov = camera.fov;
  // Yaw/pitch frame around world up: yaw 0 looks along `north`.
  const north = new THREE.Vector3(0, 0, -1).projectOnPlane(up);
  if (north.lengthSq() < 1e-6) north.set(1, 0, 0).projectOnPlane(up);
  north.normalize();
  const east = north.clone().cross(up).normalize();
  const yawOf = (v) => Math.atan2(new THREE.Vector3(...v).dot(east), new THREE.Vector3(...v).dot(north));
  const dirOf = (yaw, pitch) => north.clone().multiplyScalar(Math.cos(yaw) * Math.cos(pitch))
    .addScaledVector(east, Math.sin(yaw) * Math.cos(pitch)).addScaledVector(up, Math.sin(pitch));
  const startNode = nearest(nodes, home.position);
  const startYaw = yawOf(new THREE.Vector3(...home.target).sub(new THREE.Vector3(...home.position)).toArray());
  let on = false, at = startNode, yaw = startYaw, pitch = 0, glide = null, frame = 0;
  const position = new THREE.Vector3(...nodes[at].position);

  const ui = root.appendChild(document.createElement("div"));
  ui.className = "walk-ui";
  ui.append(Object.assign(document.createElement("style"), { textContent: WALK_CSS }));
  const marks = ui.appendChild(document.createElement("div"));
  const status = ui.appendChild(Object.assign(document.createElement("p"), { className: "walk-status" }));
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  const bar = ui.appendChild(document.createElement("div"));
  bar.className = "walk-bar";
  bar.setAttribute("role", "toolbar");
  bar.setAttribute("aria-label", "Walk");
  const button = (label, title, onclick) => {
    const b = bar.appendChild(Object.assign(document.createElement("button"), { type: "button", textContent: label, title, onclick }));
    b.setAttribute("aria-label", title);
    return b;
  };
  const toggle = button("Walk", "Walk mode: move between capture points like Street View (off: orbit)", () => setOn(!on));
  const moves = [
    button("◀", "Turn left (Left arrow or A)", () => turn(Math.PI / 6)),
    button("▲", "Step forward (Up arrow or W)", () => move(1)),
    button("▼", "Step back (Down arrow or S)", () => move(-1)),
    button("▶", "Turn right (Right arrow or D)", () => turn(-Math.PI / 6)),
  ];
  const play = button("Play walk", "Play the capture walk from the start", () => glide?.playing ? stop() : playWalk());

  const say = (text) => { status.textContent = text; };
  const apply = () => {  // the library's controls.update() turns the camera to look at target, with up = world up
    camera.position.copy(position);
    viewer.controls.target.copy(position).add(dirOf(yaw, pitch));
    viewer.forceRenderNextFrame();
  };
  const ease = (t) => t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2;
  function goAlong(points, seconds, onDone, looks) {
    const lengths = [0];
    for (let i = 1; i < points.length; i++) lengths.push(lengths[i - 1] + points[i].distanceTo(points[i - 1]));
    glide = { points, lengths, total: lengths.at(-1), seconds, start: performance.now(), onDone, looks };
  }
  function goTo(target) {
    if (target < 0 || target === at || glide) return target < 0 && say("No path that way.");
    const path = route(nodes, at, target);
    if (path.length < 2) return say("No path that way.");
    const points = path.map((i) => new THREE.Vector3(...nodes[i].position));
    const metres = points.reduce((sum, p, i) => i ? sum + p.distanceTo(points[i - 1]) : 0, 0);
    goAlong(points, Math.min(0.6 + metres / 3, 4), () => { at = target; say(`Point ${at + 1} of ${nodes.length}`); });
  }
  const move = (sign) => goTo(step(nodes, at, dirOf(yaw, 0).multiplyScalar(sign).toArray()));
  function turn(by) {
    if (glide?.playing) stop();
    const from = yaw, start = performance.now();
    glide ??= { turn: true };
    const spin = () => {
      const t = Math.min(1, (performance.now() - start) / 250);
      yaw = from + by * ease(t);
      apply();
      if (t < 1 && on) requestAnimationFrame(spin); else if (glide?.turn) glide = null;
    };
    spin();
  }
  function playWalk() {
    stop();
    const timed = scene.walk_path && track.times;  // walk_path.json: its own timestamps; else ~1.2 m/s along the nodes
    const points = (timed ? track.positions : sequence.map((i) => nodes[i].position)).map((p) => new THREE.Vector3(...p));
    const total = points.reduce((sum, p, i) => i ? sum + p.distanceTo(points[i - 1]) : 0, 0);
    const seconds = timed ? Math.max(track.times.at(-1) - track.times[0], 1) : total / 1.2;
    position.copy(points[0]);
    goAlong(points, seconds, () => {
      at = nearest(nodes, position.toArray());
      camera.fov = baseFov;
      camera.updateProjectionMatrix();
      play.textContent = "Play walk";
      say(`Point ${at + 1} of ${nodes.length}`);
    }, true);
    glide.playing = true;
    glide.times = timed ? track.times.map((t) => t - track.times[0]) : null;
    play.textContent = "Pause";
    say(`Playing ${timed ? "the walk (walk_path.json)" : "the capture walk"}. Press Pause or any move key to stop.`);
  }
  function stop() {
    if (!glide?.playing) return;
    glide = null;
    at = nearest(nodes, position.toArray());
    position.set(...nodes[at].position);
    camera.fov = baseFov;
    camera.updateProjectionMatrix();
    apply();
    play.textContent = "Play walk";
    say(`Stopped at point ${at + 1} of ${nodes.length}`);
  }
  const along = (g, s) => {  // the point s metres along the glide's polyline
    let i = 1;
    while (i < g.points.length - 1 && g.lengths[i] < s) i++;
    const span = g.lengths[i] - g.lengths[i - 1];
    return g.points[i - 1].clone().lerp(g.points[i], span > 0 ? (s - g.lengths[i - 1]) / span : 1);
  };
  function tick() {
    frame = requestAnimationFrame(tick);
    if (!on) return;
    if (glide?.points) {
      const t = Math.min(1, (performance.now() - glide.start) / 1000 / glide.seconds);
      let s = glide.total * (glide.playing ? t : ease(t));
      let sample = -1;
      if (glide.times) {  // walk_path.json: position by its own clock, its own view and field of view
        const now = t * glide.times.at(-1);
        let i = 1;
        while (i < glide.times.length - 1 && glide.times[i] < now) i++;
        const dt = glide.times[i] - glide.times[i - 1], f = dt > 0 ? Math.min(1, (now - glide.times[i - 1]) / dt) : 1;
        s = glide.lengths[i - 1] + f * (glide.lengths[i] - glide.lengths[i - 1]);
        sample = f < 0.5 ? i - 1 : i;  // ponytail: nearest sample's view (10 Hz), no slerp
      }
      position.copy(along(glide, s));
      const look = sample >= 0 && track.looks?.[sample];
      if (look) {
        yaw = yawOf(look);
        pitch = Math.asin(THREE.MathUtils.clamp(new THREE.Vector3(...look).normalize().dot(up), -1, 1));
        if (track.hfov) {  // hfov is across the video's width; the camera's fov is vertical, for this window
          const aspect = canvas.clientWidth / Math.max(canvas.clientHeight, 1);
          camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(track.hfov[sample]) / 2) / aspect));
          camera.updateProjectionMatrix();
        }
      } else if (glide.looks) {  // look ~1.5 m ahead along the walk, level
        const ahead = along(glide, Math.min(s + 1.5, glide.total)).sub(position).projectOnPlane(up);
        if (ahead.lengthSq() > 1e-4) yaw = yawOf(ahead.toArray());
      }
      apply();
      if (t >= 1) { const done = glide.onDone; glide = null; done(); }
    }
    placeMarks();
  }
  const project = new THREE.Vector3();
  function placeMarks() {  // floor dots for nodes within 12 m ahead, arrows toward the neighbours
    camera.updateMatrixWorld();
    const width = root.clientWidth, height = root.clientHeight, here = new THREE.Vector3(...nodes[at].position);
    const items = [];
    const screen = (p) => {
      project.set(...p).addScaledVector(up, -EYE_DROP_M).project(camera);
      return project.z < 1 && Math.abs(project.x) < 1.2 && Math.abs(project.y) < 1.2
        ? [(project.x + 1) / 2 * width, (1 - project.y) / 2 * height] : null;
    };
    if (!glide?.points) {
      nodes.forEach((node, i) => {
        if (i === at || nodes[at].neighbours.includes(i) || here.distanceTo(new THREE.Vector3(...node.position)) > 12) return;
        const xy = screen(node.position);
        if (xy) items.push(Object.assign(document.createElement("span"), { className: "walk-dot", style: `left:${xy[0]}px;top:${xy[1]}px` }));
      });
      for (const n of nodes[at].neighbours) {
        const dir = new THREE.Vector3(...nodes[n].position).sub(here).projectOnPlane(up).normalize();
        const xy = screen(here.clone().addScaledVector(dir, 2.5).toArray());  // on the floor ~30° below the horizon
        if (!xy) continue;
        const arrow = Object.assign(document.createElement("button"), { type: "button", className: "walk-arrow", textContent: "▲",
          onclick: (event) => { event.stopPropagation(); goTo(n); } });
        const ahead = here.clone().addScaledVector(dir, 3.5);
        const tip = screen(ahead.toArray()) || [xy[0], xy[1] - 1];
        arrow.style.cssText = `left:${xy[0]}px;top:${xy[1]}px;transform:rotate(${Math.atan2(tip[0] - xy[0], xy[1] - tip[1])}rad)`;
        arrow.setAttribute("aria-label", `Walk to point ${n + 1}, ${here.distanceTo(new THREE.Vector3(...nodes[n].position)).toFixed(1)} m`);
        items.push(arrow);
      }
    }
    const key = items.map((item) => item.className + item.style.cssText).join();
    if (key !== marks.dataset.key) { marks.dataset.key = key; marks.replaceChildren(...items); }
  }

  // Pointer: drag looks, a click walks. Listeners on the library's canvas only run while walking.
  let down = null;
  const pointer = (event) => new THREE.Vector2(event.offsetX / canvas.clientWidth * 2 - 1, 1 - event.offsetY / canvas.clientHeight * 2);
  const listeners = {
    pointerdown(event) {
      if (!on || event.button !== 0) return;
      canvas.setPointerCapture(event.pointerId);
      down = { x: event.clientX, y: event.clientY, yaw, pitch, time: performance.now(), moved: false };
    },
    pointermove(event) {
      if (!on || !down) return;
      const dx = event.clientX - down.x, dy = event.clientY - down.y;
      if (Math.hypot(dx, dy) > 4) down.moved = true;
      if (!down.moved || glide?.points) return;
      const perPixel = THREE.MathUtils.degToRad(camera.fov) / canvas.clientHeight;  // the world follows the pointer
      yaw = down.yaw + dx * perPixel;
      pitch = THREE.MathUtils.clamp(down.pitch + dy * perPixel, -1.35, 1.35);  // < the controls' polar limits
      apply();
    },
    pointerup(event) {
      if (!on || !down) return;
      const click = !down.moved && performance.now() - down.time < 500;
      down = null;
      if (!click) return;
      if (glide?.playing) return stop();
      const ray = new THREE.Raycaster();
      ray.setFromCamera(pointer(event), camera);
      // A dot within 24 px wins; else the bearing and floor distance of the click (walk.pick).
      const at2 = [event.offsetX, event.offsetY];
      let best = -1, bestPx = 24;
      nodes.forEach((node, i) => {
        project.set(...node.position).addScaledVector(up, -EYE_DROP_M).project(camera);
        if (project.z >= 1) return;
        const px = Math.hypot((project.x + 1) / 2 * canvas.clientWidth - at2[0], (1 - project.y) / 2 * canvas.clientHeight - at2[1]);
        if (px < bestPx && position.distanceTo(new THREE.Vector3(...node.position)) < 12) { best = i; bestPx = px; }
      });
      goTo(best >= 0 ? best : pick(nodes, at, ray.ray.direction.toArray()));
    },
    wheel(event) {
      if (!on) return;
      event.preventDefault();
      camera.fov = THREE.MathUtils.clamp(camera.fov * Math.exp(event.deltaY * 0.001), 25, 100);
      camera.updateProjectionMatrix();
      viewer.forceRenderNextFrame();
    },
  };
  for (const [name, fn] of Object.entries(listeners)) canvas.addEventListener(name, fn, { passive: name !== "wheel" });
  const keys = (event) => {
    if (!on || event.altKey || event.ctrlKey || event.metaKey || !root.isConnected || event.target.closest?.("input, select, textarea")) return;
    const action = { ArrowUp: () => move(1), KeyW: () => move(1), ArrowDown: () => move(-1), KeyS: () => move(-1),
      ArrowLeft: () => turn(Math.PI / 6), KeyA: () => turn(Math.PI / 6), ArrowRight: () => turn(-Math.PI / 6), KeyD: () => turn(-Math.PI / 6) }[event.code];
    if (!action) return;
    event.preventDefault();
    if (glide?.playing) stop();
    action();
  };
  window.addEventListener("keydown", keys);

  function setOn(value) {
    on = value;
    toggle.setAttribute("aria-pressed", String(on));
    for (const b of [...moves, play]) b.hidden = !on;
    root.dataset.walk = on ? "on" : "off";  // pages hide their orbit help with this
    settle();
    viewer.controls.enabled = !on;
    // The library's click handler glides its orbit target to the clicked splat; not while walking.
    canvas[on ? "removeEventListener" : "addEventListener"]("pointerup", viewer.mouseUpListener);
    marks.replaceChildren();
    delete marks.dataset.key;
    if (on) {
      position.set(...nodes[at].position);
      apply();
      say(`Walk mode · point ${at + 1} of ${nodes.length} · drag to look, click the floor or an arrow to walk, arrow keys or WASD, scroll to zoom`);
    } else {
      glide = null;
      camera.fov = baseFov;
      camera.updateProjectionMatrix();
      say("");
      play.textContent = "Play walk";
    }
  }
  onAbort(signal, () => {
    cancelAnimationFrame(frame);
    window.removeEventListener("keydown", keys);
    for (const [name, fn] of Object.entries(listeners)) canvas.removeEventListener(name, fn);
    ui.remove();
  });
  setOn(true);
  tick();
  return {
    active: () => on,
    reset() {
      stop();
      glide = null;
      at = startNode; yaw = startYaw; pitch = 0;
      position.set(...nodes[at].position);
      camera.fov = baseFov;
      camera.updateProjectionMatrix();
      apply();
      say(`Point ${at + 1} of ${nodes.length}`);
    },
    level() { pitch = 0; apply(); },
  };
}

/** A three.js canvas with orbit controls that draws only when the view changes. */
function scene3(stage, signal, up) {
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x131517);
  const camera = new THREE.PerspectiveCamera(45, 1, 0.01, 100);
  camera.up.fromArray(up);  // before OrbitControls, which reads it once
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.listenToKeyEvents(window);  // arrow keys pan
  stage.append(renderer.domElement);
  let dirty = true, home = null;
  const observer = new ResizeObserver(() => {
    const width = stage.clientWidth, height = Math.max(stage.clientHeight, 1);
    renderer.setSize(width, height);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    dirty = true;
  });
  observer.observe(stage);
  // An open viewer left alone must not hold the GPU: a forgotten tab took 95% of the card and made two
  // overnight fits time out (2026-11-11). No drawing after IDLE_MS without input; any input resumes.
  const IDLE_MS = 5 * 60 * 1000;
  let touched = performance.now();
  const touch = () => { touched = performance.now(); dirty = true; };
  for (const type of ["pointerdown", "pointermove", "wheel", "keydown"]) window.addEventListener(type, touch, { signal, passive: true });
  renderer.setAnimationLoop(() => {
    if (document.hidden || performance.now() - touched > IDLE_MS) return;
    if (controls.update() || dirty) { dirty = false; renderer.render(scene, camera); }
  });
  onAbort(signal, () => {
    renderer.setAnimationLoop(null);
    observer.disconnect();
    controls.dispose();
    scene.traverse((node) => {
      node.geometry?.dispose();
      for (const material of [node.material].flat().filter(Boolean)) {
        for (const value of Object.values(material)) if (value?.isTexture) value.dispose();
        material.dispose();
      }
    });
    scene.environment?.dispose();
    renderer.dispose();
    renderer.forceContextLoss();
    renderer.domElement.remove();
  });
  const view = {
    renderer, scene, camera, invalidate() { dirty = true; },
    reset() {
      controls.enableDamping = false;
      controls.update();  // undamped, update() spends and clears leftover drag momentum before the jump
      controls.enableDamping = true;
      camera.position.fromArray(home.position);
      controls.target.fromArray(home.target);
      controls.update();
      dirty = true;
    },
    level() {
      controls.enableDamping = false;
      controls.update();
      controls.enableDamping = true;
      levelView(camera, controls, up);
      dirty = true;
    },
    /** Start at `start` ({position, target}), or frame `object` from `direction` when start is null. */
    frame(object, start, direction) {
      const sphere = new THREE.Box3().setFromObject(object).getBoundingSphere(new THREE.Sphere());
      if (!(sphere.radius > 0) || !Number.isFinite(sphere.radius)) throw new Error("the file has nothing to draw");
      camera.near = sphere.radius / 1000;
      camera.far = sphere.radius * 100 + (start ? new THREE.Vector3().fromArray(start.position).distanceTo(sphere.center) : 0);
      camera.updateProjectionMatrix();
      const distance = (1.15 * sphere.radius) / Math.sin(THREE.MathUtils.degToRad(camera.fov / 2));
      home = start || { target: sphere.center.toArray(),
        position: new THREE.Vector3(...direction).normalize().multiplyScalar(distance).add(sphere.center).toArray() };
      view.reset();
    },
  };
  return view;
}

/** A PLY point cloud (scene.ply): same world frame and start camera as the splat. */
export async function points(stage, blob, { scene, signal, robots }) {
  const { PLYLoader } = await import("three/addons/loaders/PLYLoader.js");
  const geometry = new PLYLoader().parse(await blob.arrayBuffer());
  signal.throwIfAborted();
  geometry.computeBoundingSphere();
  const home = homeOf(scene);
  const view = scene3(stage, signal, home.up);
  view.camera.fov = home.fov || view.camera.fov;
  // ~1 point per input pixel. three sizes attenuated points as if the fov were 90°, so scale up for this one.
  const size = Math.max((geometry.boundingSphere?.radius || 1) / 500, 0.002) / Math.tan(THREE.MathUtils.degToRad(view.camera.fov / 2));
  const cloud = new THREE.Points(geometry, new THREE.PointsMaterial({ size, vertexColors: geometry.hasAttribute("color") }));
  view.scene.add(cloud);
  view.frame(cloud, home);
  // Same world frame as the splat, so the same robot tools work on the point cloud.
  robotTools({ viewer: { camera: view.camera, renderer: view.renderer, forceRenderNextFrame: view.invalidate },
               root: stage, threeScene: view.scene, scene, signal, robots, home });
  return view;
}

/** A glTF binary (object meshes with PBR + EXT_texture_webp, or the spatial scene.glb point cloud).
 * glTF is +Y up by definition, so no scene up applies; the camera frames the model's bounds. */
export async function glb(stage, blob, { signal, direction = [0.6, 0.4, 1] }) {
  const [{ GLTFLoader }, { RoomEnvironment }] = await Promise.all([
    import("three/addons/loaders/GLTFLoader.js"), import("three/addons/environments/RoomEnvironment.js")]);
  const gltf = await new GLTFLoader().parseAsync(await blob.arrayBuffer(), "");
  signal.throwIfAborted();
  const view = scene3(stage, signal, [0, 1, 0]);
  view.renderer.toneMapping = THREE.NeutralToneMapping;
  const pmrem = new THREE.PMREMGenerator(view.renderer);  // neutral studio light for PBR materials
  const room = new RoomEnvironment();
  view.scene.environment = pmrem.fromScene(room, 0.04).texture;
  room.dispose();
  pmrem.dispose();
  gltf.scene.traverse((node) => {
    if (node.isPoints) { node.material.size = 2; node.material.toneMapped = false; }  // glTF points are 1 px
  });
  view.scene.add(gltf.scene);
  view.frame(gltf.scene, null, direction);
  return view;
}

const ROBOT_CSS = `
.robot-panel { position: absolute; right: 16px; top: 12px; width: min(300px, calc(100% - 32px)); pointer-events: auto;
  font: 13px/1.4 system-ui, sans-serif; color: #f0f1f2; background: rgba(19, 21, 23, 0.88); border: 1px solid #5a5650; border-radius: 10px; }
.robot-panel summary { cursor: pointer; padding: 8px 12px; min-height: 24px; font-weight: 500; }
.robot-panel summary:focus-visible, .robot-panel button:focus-visible, .robot-panel input:focus-visible, .robot-panel select:focus-visible {
  outline: 2px solid #d99668; outline-offset: 2px; }
.robot-body { display: grid; gap: 8px; padding: 0 12px 12px; }
.robot-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: end; }
.robot-panel label { display: grid; gap: 2px; font-size: 12px; color: #b9b6b0; flex: 1 1 70px; }
.robot-panel select, .robot-panel input[type="number"] { font: inherit; color: inherit; background: #1d2023; border: 1px solid #5a5650;
  border-radius: 6px; padding: 5px 6px; min-height: 32px; width: 100%; box-sizing: border-box; }
.robot-panel button { font: inherit; color: inherit; min-height: 36px; min-width: 36px; padding: 5px 10px; border-radius: 8px;
  border: 1px solid #5a5650; background: #24282c; cursor: pointer; }
.robot-panel button[aria-pressed="true"], .robot-panel button.primary { border-color: #d99668; color: #d99668; }
.robot-panel button:disabled { opacity: 0.5; cursor: default; }
.robot-panel input[type="range"] { flex: 1 1 120px; accent-color: #d99668; }
.robot-status { margin: 0; color: #d6d3cd; overflow-wrap: anywhere; }
.robot-note { margin: 0; font-size: 11px; color: #8f8b85; }
.viewer-root[data-placing="on"] canvas, .viewer-stage[data-placing="on"] canvas { cursor: crosshair; }
.robot-tasks { border-top: 1px solid #3a3733; padding-top: 4px; }
.robot-tasks summary { padding: 4px 0; }
.robot-tasks .robot-body { padding: 0; }
.robot-panel input[type="text"] { font: inherit; color: inherit; background: #1d2023; border: 1px solid #5a5650; border-radius: 6px;
  padding: 5px 6px; min-height: 32px; width: 100%; box-sizing: border-box; }
.robot-queue { margin: 0; padding-left: 20px; max-height: 150px; overflow: auto; font-size: 12px; }
.robot-queue li { margin: 2px 0; }
.robot-queue button { min-height: 24px; min-width: 24px; padding: 0 6px; margin-left: 6px; }
.robot-queue .ok { color: #68d996; }
.robot-queue .bad { color: #e8846b; }
.robot-menu { position: absolute; z-index: 5; min-width: 210px; max-width: 280px; display: grid; gap: 2px; padding: 6px; pointer-events: auto;
  font: 13px/1.4 system-ui, sans-serif; color: #f0f1f2; background: rgba(19, 21, 23, 0.94); border: 1px solid #d99668; border-radius: 10px; }
.robot-menu p { margin: 0 4px 4px; font-size: 12px; color: #b9b6b0; }
.robot-menu button { font: inherit; color: inherit; text-align: left; min-height: 34px; padding: 4px 10px; border-radius: 8px;
  border: 1px solid transparent; background: transparent; cursor: pointer; }
.robot-menu button:hover:not(:disabled), .robot-menu button:focus-visible { border-color: #d99668; outline: none; }
.robot-menu button:disabled { opacity: 0.55; cursor: default; }`;

/** Robots in the scene (dashboard splat viewer, orbit and walk modes): pick a robot from GET /robots, click
 * the floor to place it, turn it (buttons or Q/E), then Simulate: POST /jobs/<id>/robot_sim runs MuJoCo on
 * the server (spatial/service/robot_sim.py) and its rollout.json (50 Hz world poses per body, Augur frame)
 * plays back here by setting each body node of the robot's GLB. The floor for placing is collision.json's
 * (scene.floor_height), else the capture track's median height minus EYE_DROP_M, then the simulator's own
 * floor once a run has come back. Walk to: click the placed robot (or press "Walk to…"), then click the floor;
 * the server plans a path over the scene's heightfield and the robot's walking policy follows it (a scripted
 * go-to, simulated then played back, not live control). The next walk starts where that one ended.
 * Returns null when the server has no robots. */
// One visible line where the robot panel would be, so a missing panel always says why.
const robotNote = (root, text) => Object.assign(root.appendChild(document.createElement("p")), { textContent: text,
  style: "position:absolute;right:16px;top:12px;margin:0;padding:8px 12px;max-width:300px;font:13px/1.4 system-ui;color:#f0f1f2;background:rgba(19,21,23,.88);border:1px solid #5a5650;border-radius:10px" });

/** Mounts the robot panel in a spatial job's view (splat or points), or says why it cannot. Never throws, never blocks the view.
 * ponytail: the panel and the simulator assume a gravity-levelled +Y-up world; other worlds get the note, not wrong physics. */
function robotTools({ robots, home, root, signal, ...rest }) {
  if (!robots) return;
  if (!(home.up[1] > 0.999)) return void robotNote(root, "Robot sim needs a gravity-levelled (+Y up) world. This job's up is not +Y.");
  robotPanel({ root, signal, ...rest, ...robots }).catch((error) => { if (!signal.aborted) robotNote(root, `Robot sim unavailable: ${error.message}`); });
}

async function robotPanel({ viewer, root, threeScene, scene, signal, api, jobId }) {
  const robots = (await (await api("/robots", { signal })).json()).robots.filter((robot) => robot.glb);
  if (signal.aborted) return null;
  if (!robots.length) throw new Error("the server has no robot models (spatial/service/robot_sim.py --build-web)");
  const gltfLoader = import("three/addons/loaders/GLTFLoader.js");  // not awaited here: the panel must not wait for it
  const up = new THREE.Vector3(0, 1, 0), camera = viewer.camera, canvas = viewer.renderer.domElement;
  const sun = new THREE.DirectionalLight(0xffffff, 1.6);
  sun.position.set(2, 6, 3);
  threeScene.add(new THREE.HemisphereLight(0xffffff, 0x3a3631, 1.4), sun);
  const track = trackOf(scene);
  const heights = track ? track.positions.map((p) => p[1]).sort((a, b) => a - b) : [];
  let floorY = Number.isFinite(scene.floor_height) ? scene.floor_height
    : heights.length ? heights[heights.length >> 1] - EYE_DROP_M : 0;
  let floorSource = Number.isFinite(scene.floor_height) ? "collision.json" : heights.length ? "capture track − 1.4 m" : "y = 0";

  const make = (tag, props = {}, ...children) => { const node = Object.assign(document.createElement(tag), props); node.append(...children); return node; };
  const panel = root.appendChild(make("details", { className: "robot-panel", open: true }));
  panel.append(make("style", { textContent: ROBOT_CSS }));
  const field = (text, input) => make("label", {}, text, input);
  const number = (value, min, max, step) => make("input", { type: "number", value, min, max, step });
  const picker = make("select", {}, ...robots.map((robot) => make("option", { value: robot.id },
    `${robot.name}${robot.has_policy ? "" : " (stand only)"}${robot.flat_check?.fell ? " (falls on flat floor)" : ""}`)));
  const vx = number(0.5, -1, 2, 0.1), wz = number(0, -2, 2, 0.1), seconds = number(8, 1, 60, 1);
  const place = make("button", { type: "button", textContent: "Place", title: "Click the floor to place the robot" });
  const left = make("button", { type: "button", textContent: "⟲", title: "Turn left 15° (Q)" });
  const right = make("button", { type: "button", textContent: "⟳", title: "Turn right 15° (E)" });
  const run = make("button", { type: "button", className: "primary", textContent: "Simulate", disabled: true });
  const follow = make("button", { type: "button", textContent: "Walk the recorded route", disabled: true,
    title: "The robot walks the route the person walked while recording (up to 2 minutes of walking)" });
  const go = make("button", { type: "button", textContent: "Walk to…", disabled: true,
    title: "Then click the floor: the robot plans a path and walks there. Clicking the robot does the same." });
  const play = make("button", { type: "button", textContent: "Play", disabled: true });
  const scrub = make("input", { type: "range", min: 0, max: 0, step: 1, value: 0, disabled: true });
  const status = make("p", { className: "robot-status" });
  const note = make("p", { className: "robot-note" });
  left.setAttribute("aria-label", "Turn left 15 degrees");
  right.setAttribute("aria-label", "Turn right 15 degrees");
  scrub.setAttribute("aria-label", "Rollout time");
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  panel.append(make("summary", {}, "Robot sim"), make("div", { className: "robot-body" },
    field("Robot", picker), make("div", { className: "robot-row" }, place, left, right, go),
    make("div", { className: "robot-row" }, field("Forward m/s", vx), field("Turn rad/s", wz), field("Seconds", seconds)),
    run, follow, make("div", { className: "robot-row" }, play, scrub), status, note));

  const holder = new THREE.Group();
  holder.visible = false;
  threeScene.add(holder);
  const arrow = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0.02, 0), 0.6, 0xd99668, 0.15, 0.1);
  const models = {};
  let robot = robots[0], model = null, spawn = null, yaw = 0, placing = false, rollout = null, nodes = [], playing = false;
  let t0 = 0, frame = 0, raf = 0, going = false, pressed = false, busy = false;
  const green = 0x68d996;  // goal ring and planned path
  const marker = new THREE.Mesh(new THREE.RingGeometry(0.12, 0.18, 32).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: green, side: THREE.DoubleSide }));
  const trail = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: green }));
  marker.visible = trail.visible = false;
  trail.frustumCulled = false;
  threeScene.add(marker, trail);
  const ready = () => { run.disabled = busy || !spawn; go.disabled = busy || !spawn || !robot.has_policy;
    follow.disabled = busy || !robot.has_policy || !scene.walk_path; tasksReady(); };
  const say = (text) => { status.textContent = text; };
  const draw = () => viewer.forceRenderNextFrame();
  const describe = (r) => { note.textContent = `${r.licence}${r.flat_check ? ` · flat-floor check: ${r.flat_check.fell
    ? `fell at ${r.flat_check.fell_at_s} s` : `walked ${r.flat_check.displacement_m} m, stayed up`}` : ""} · floor from ${floorSource}`; };

  function load(entry) {
    models[entry.id] ??= api(`/robots/${entry.id}.glb`, { signal }).then((r) => r.arrayBuffer())
      .then(async (data) => new (await gltfLoader).GLTFLoader().parseAsync(data, "")).then((gltf) => {
        gltf.scene.traverse((node) => {
          if (node.isMesh && node.geometry.hasAttribute("color")) {
            node.material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.55, metalness: 0.15 });
          }
          node.userData.rest = { p: node.position.clone(), q: node.quaternion.clone() };
        });
        return gltf.scene;
      });
    return models[entry.id];
  }
  function stopRollout() {  // back to the preview: the GLB's rest transforms under the placed holder
    if (!rollout) return;
    setPlaying(false);
    rollout = null;
    model.traverse((node) => { if (node.userData.rest) { node.position.copy(node.userData.rest.p); node.quaternion.copy(node.userData.rest.q); } });
    things.forEach(posePlaced);  // parts back where they were placed
    arrow.visible = true;
    play.disabled = scrub.disabled = true;
  }
  function pose() {  // preview: the GLB stands at y = 0 facing +X; put it at the spawn, turned by yaw about +Y
    if (!model) return;
    stopRollout();
    holder.visible = Boolean(spawn);
    if (spawn) holder.position.copy(spawn);
    holder.quaternion.setFromAxisAngle(up, yaw);
    marker.visible = trail.visible = false;
    ready();
    draw();
  }
  async function choose(id) {
    const entry = robots.find((item) => item.id === id);
    robot = entry;
    describe(entry);
    say(`Loading ${entry.name}…`);
    try {
      const loaded = await load(entry);
      if (signal.aborted || robot !== entry) return;
      if (model) { stopRollout(); holder.remove(model); }
      model = loaded;
      holder.add(model, arrow);
      say(spawn ? `${entry.name} ready. Simulate, or Place it elsewhere.` : "Press Place, then click the floor.");
      pose();
    } catch (error) { if (!signal.aborted) say(`Couldn't load ${entry.name}: ${error.message}`); }
  }
  const turn = (by) => { yaw += by; pose(); };

  // Placing: capture-phase listeners on the canvas run before the orbit and walk handlers and keep the click from them.
  const ndc = (event) => new THREE.Vector2(event.offsetX / canvas.clientWidth * 2 - 1, 1 - event.offsetY / canvas.clientHeight * 2);
  function setPlacing(on) {
    placing = on;
    if (on) setGoing(false);
    place.setAttribute("aria-pressed", String(on));
    root.dataset.placing = on ? "on" : "off";
    if (on) say("Click the floor where the robot should stand.");
  }
  function setGoing(on) {
    if (on) setPlacing(false);
    going = on;
    go.setAttribute("aria-pressed", String(on));
    root.dataset.placing = on ? "on" : "off";
    if (on) say(`Click the floor where ${robot.name} should walk to.`);
  }
  const ray = new THREE.Raycaster();
  ray.params.Line.threshold = 0.05;  // the heading arrow is a line: the default 1 m would make it a huge target
  const onRobot = (event) => {
    if (!holder.visible || !model || busy || !robot.has_policy) return false;
    ray.setFromCamera(ndc(event), camera);
    return ray.intersectObject(holder, true).length > 0;
  };
  const intercept = {
    pointerdown(event) {
      if (event.button !== 0) return;
      down = [event.offsetX, event.offsetY];
      closeMenu();
      if (placingThing) return event.stopImmediatePropagation();
      pressed = !placing && !going && onRobot(event);
      if (placing || going || pressed) event.stopImmediatePropagation();
    },
    pointerup(event) {
      if (event.button !== 0) return;
      if (placingThing) { event.stopImmediatePropagation(); return void placeAt(event); }
      if (pressed) { pressed = false; event.stopImmediatePropagation(); return setGoing(true); }
      if (!placing && !going) {  // click tasks: a click (not a drag) on a part, a table or the floor opens its menu
        const click = down && Math.hypot(event.offsetX - down[0], event.offsetY - down[1]) < 6, hit = tasking && click && !busy && pickAt(event);
        if (hit) { event.stopImmediatePropagation(); openMenu(event, hit); }
        return;
      }
      event.stopImmediatePropagation();
      ray.setFromCamera(ndc(event), camera);
      const hit = ray.ray.intersectPlane(new THREE.Plane(up, -floorY), new THREE.Vector3());
      if (!hit || hit.distanceTo(camera.position) > 40) return say("That click doesn't reach the floor; click lower in the view.");
      if (going) {
        setGoing(false);
        marker.position.copy(hit).y += 0.02;
        marker.visible = true;
        trail.visible = false;
        draw();
        return simulate(hit);
      }
      setPlacing(false);
      settle(hit);
    },
  };
  for (const [name, fn] of Object.entries(intercept)) canvas.addEventListener(name, fn, { capture: true });
  const keys = (event) => {
    if (!root.isConnected || event.altKey || event.ctrlKey || event.metaKey || event.target.closest?.("input, select, textarea")) return;
    if (event.code === "KeyQ" || event.code === "KeyE") { event.preventDefault(); turn(event.code === "KeyQ" ? Math.PI / 12 : -Math.PI / 12); }
  };
  window.addEventListener("keydown", keys);

  // Playback: each body node gets its world pose from the frame (through its parent's inverse, which stays fixed).
  const one = new THREE.Vector3(1, 1, 1), world = new THREE.Matrix4(), local = new THREE.Matrix4();
  const p = new THREE.Vector3(), q = new THREE.Quaternion();
  function show(index) {
    frame = Math.max(0, Math.min(index, rollout.frames.length - 1));
    const values = rollout.frames[frame];
    nodes.forEach((node, i) => {
      if (!node) return;
      p.fromArray(values, 7 * i);
      q.fromArray(values, 7 * i + 3);  // [qx, qy, qz, qw]: three's order
      local.copy(node.parent.matrixWorld).invert().multiply(world.compose(p, q, one));
      local.decompose(node.position, node.quaternion, node.scale);
    });
    rollout.objects?.names?.forEach((name, i) => {  // robot_task's movable parts: world poses, MuJoCo body axes
      const thing = things.find((item) => item.name === name), values = rollout.objects.frames[frame]?.[i];
      if (thing && values) { thing.node.position.fromArray(values, 0); thing.node.quaternion.fromArray(values, 3); }
    });
    scrub.value = frame;
    draw();
  }
  function setPlaying(on) {
    playing = on && Boolean(rollout);
    if (playing) {
      if (frame >= rollout.frames.length - 1) frame = 0;
      t0 = performance.now() - frame / rollout.fps * 1000;
    }
    play.textContent = playing ? "Pause" : "Play";
  }
  function tick() {
    raf = requestAnimationFrame(tick);
    if (!playing) return;
    const index = Math.floor((performance.now() - t0) / 1000 * rollout.fps);
    show(index);
    if (index >= rollout.frames.length - 1) setPlaying(false);
  }
  // One robot_sim (or robot_task) request; the server's error text when it refuses (400 off the scene, 500 failed). The
  // server runs one simulation at a time and answers 409 while another runs, e.g. a first placing in a world (minutes)
  // that a closed or switched view left going. Wait for it: failing there made a just-placed robot vanish (2026-11-11).
  let queued = false;  // waiting behind another run; the status clocks say so
  async function post(body, endpoint = "robot_sim") {
    queued = false;
    for (;;) {
      try {
        const response = await api(`/jobs/${jobId}/${endpoint}`, { method: "POST", signal,
          headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
        return result;
      } catch (error) {
        if (error.status !== 409 || !/already running/.test(error.message) || signal.aborted) throw error;
      }
      queued = true;
      await new Promise((resolve) => setTimeout(resolve, 3000));
    }
  }
  // Placing: a 0.02 s run on the server stands the robot where the simulator would (its floor height and the
  // terrain under the feet, moved up to 0.75 m off a wall or a box), so the preview never sits in the floor or a wall.
  async function settle(point) {
    const entry = robot, started = performance.now(), before = spawn;
    busy = place.disabled = picker.disabled = true;
    spawn = point.clone();  // show it where it was clicked at once; the server's answer then moves it onto the real floor
    pose();
    const clock = setInterval(() => say(`${entry.name} placed. ${queued ? "Another robot run is going on the server; this spot is checked once it ends"
      : "The server is checking the floor and walls (the first time in a world takes a minute or two)"}… ${Math.round((performance.now() - started) / 1000)} s`), 500);
    try {
      const o = (await post({ robot: entry.id, spawn: point.toArray(), yaw, seconds: 0.02, cmd: { vx: 0, wz: 0 } })).outcome;
      if (signal.aborted || robot !== entry) return;
      if (o.fell) throw new Error(`${entry.name} can't stand there (${o.failure_mode}); pick open floor`);
      floorY = o.scene.floor_height_m;
      floorSource = `the simulator (${o.scene.geometry})`;
      describe(entry);
      spawn = new THREE.Vector3(...o.start_augur);
      const moved = o.spawn_adjusted_m > 0.01 ? ` (moved ${o.spawn_adjusted_m.toFixed(2)} m to clear floor)` : "";
      say(`Placed at (${spawn.x.toFixed(2)}, ${spawn.y.toFixed(2)}, ${spawn.z.toFixed(2)})${moved}. Turn it, then Simulate.`);
    } catch (error) {
      spawn = before;  // back to where it stood (or nowhere)
      if (!signal.aborted) say(`Couldn't place ${entry.name}: ${error.message}`);
    } finally {
      clearInterval(clock);
      busy = place.disabled = picker.disabled = false;
      pose();
    }
  }
  async function simulate(goal) {  // goal: a floor point to walk to (THREE.Vector3), else the fixed command
    const route = goal === "route";  // the recording's own route; the server starts it where the recording starts
    goal = goal?.isVector3 ? goal : null;
    if (busy || (!spawn && !route)) return;
    // A walk gets the server's full 60 s budget: the run ends as soon as the robot stands at the goal.
    const body = route ? { robot: robot.id, follow: true, yaw, seconds: 120, cmd: { vx: Number(vx.value) || 0.5, wz: 0 } }
      : { robot: robot.id, spawn: spawn.toArray(), yaw, seconds: goal ? 60 : Number(seconds.value) || 8,
          cmd: { vx: Number(vx.value) || 0, wz: Number(wz.value) || 0 }, ...(goal && { goal: goal.toArray() }) };
    const entry = robot;
    busy = place.disabled = picker.disabled = true;
    if (!goal) marker.visible = trail.visible = false;
    ready();
    const started = performance.now();
    const clock = setInterval(() => say(`Simulating ${entry.name} on the server (CPU MuJoCo)${queued ? " once the robot run already going there ends" : ""}… ${Math.round((performance.now() - started) / 1000)} s`), 500);
    try {
      const result = await post(body);
      const data = await (await api(result.files["rollout.json"], { signal })).json();
      if (signal.aborted) return;
      const o = result.outcome;
      if (Number.isFinite(o.scene?.floor_height_m)) { floorY = o.scene.floor_height_m; floorSource = `the simulator (${o.scene.geometry})`; describe(entry); }
      startPlayback(data);
      const hits = o.collisions.map((c) => c.body).slice(0, 3).join(", ");
      if (o.goal?.path_augur) {
        trail.geometry.setFromPoints(o.goal.path_augur.map(([x, y, z]) => new THREE.Vector3(x, y + 0.03, z)));
        trail.visible = true;
      }
      if ((goal || route) && !o.fell && data.frames.length > 1) {  // the next walk starts where this one ended
        spawn = new THREE.Vector3(...o.end_augur).setY(floorY);
        yaw = o.end_yaw_rad;
      }
      const went = !o.goal ? "" : o.goal.reached ? `reached the goal in ${o.goal.reached_at_s} s · `
        : o.failure_mode === "blocked" ? "no way to that point (blocked, or off the scanned floor) · "
        : `did not reach the goal (${o.failure_mode}, ${o.goal.distance_left_m} m left) · `;
      const ended = { left_scene: "walked off the scanned scene", unscanned: "walked onto unscanned floor (stopped there)",
        stalled: "stalled (barely moved)", diverged: "the physics diverged" }[o.failure_mode];
      say(`${o.robot_name}: ${went}${o.fell ? `fell at ${o.fell_at_s} s` : "stayed up"}, walked ${o.distance_m} m in ${o.seconds} s`
        + `${!o.goal && ended ? ` · ${ended}` : ""}`
        + `${o.collisions.length ? ` · touched the scene with ${hits}${o.collisions.length > 3 ? "…" : ""}` : " · no collisions"}`
        + ` · run ${result.run} (simulated data)`);
    } catch (error) {
      if (!signal.aborted) say(`Simulation failed: ${error.message}`);
    } finally {
      clearInterval(clock);
      busy = place.disabled = picker.disabled = false;
      ready();
    }
  }

  function startPlayback(data) {  // a rollout (robot_sim or robot_task): world poses per body, 50 Hz
    stopRollout();
    holder.position.set(0, 0, 0);  // rollout poses are world poses
    holder.quaternion.identity();
    holder.updateMatrixWorld(true);
    arrow.visible = false;
    rollout = data;
    nodes = data.bodies.map((name) => model.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(name)) || null);
    scrub.max = data.frames.length - 1;
    play.disabled = scrub.disabled = false;
    show(0);
    setPlaying(true);
  }

  // ---- Objects and click tasks (Sims-style). Place generated tables (GET /assets: the object creator's GLBs) and
  // parts, then with "Click tasks" on, click a part, a table or the floor for what the robot can do there. The
  // clicks queue robot_task steps; Run simulates them on the server (POST /jobs/<id>/robot_task) and plays the
  // episode back; "Run + save episode" also adds it to a LeRobot dataset, the prompt as its task. Synthetic data.
  const REACHING = new Set(["t2", "galbot_s1", "galbot_one"]);  // robot_sim.ARMS arms with a reach spot: these pick and place
  const TABLE_SIZE = [1.0, 0.6, 0.75], PART_SIZE = [0.04, 0.04, 0.06];  // metres: width, depth, height (robot_task "size")
  const PARTS = { red: [0.85, 0.12, 0.1], blue: [0.12, 0.32, 0.85], green: [0.15, 0.62, 0.22], yellow: [0.95, 0.78, 0.1] };
  const MJ_AXES = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);  // MuJoCo body axes (z up) in the Augur world
  const r3 = (value) => Math.round(value * 1000) / 1000;
  const things = [], queue = [];  // placed tables and parts; queued steps {step, text, meta, result}
  let assetList = [], placingThing = null, menu = null, down = null, tasking = false, envMap = null, promptEdited = false;
  const storeKey = `augur-robot-things-${jobId}`;
  const objectsRow = make("div", { className: "robot-row" });
  const tasksButton = make("button", { type: "button", textContent: "Click tasks", title: "Then click a part, a table or the floor for what the robot can do there" });
  const clearTasks = make("button", { type: "button", textContent: "Clear tasks" });
  const queueList = make("ol", { className: "robot-queue" });
  const promptField = make("input", { type: "text", placeholder: "Written from the clicks; edit it" });
  const datasetField = make("input", { type: "text", value: `${jobId.slice(0, 8)}-tasks`, spellcheck: false });
  const runTasks = make("button", { type: "button", className: "primary", textContent: "Run tasks", disabled: true });
  const saveTasks = make("button", { type: "button", textContent: "Run + save episode", disabled: true,
    title: "Simulate, then add the episode to the dataset named below (LeRobot v3; the prompt is its task)" });
  tasksButton.setAttribute("aria-pressed", "false");
  queueList.setAttribute("aria-label", "Queued tasks");
  panel.querySelector(".robot-body").append(make("details", { className: "robot-tasks", open: true }, make("summary", {}, "Objects and tasks"),
    make("div", { className: "robot-body" }, objectsRow, make("div", { className: "robot-row" }, tasksButton, clearTasks), queueList,
      field("Prompt", promptField), field("Dataset", datasetField), make("div", { className: "robot-row" }, runTasks, saveTasks),
      make("p", { className: "robot-note", textContent: "Tables come from the object creator (Objects tab). T2 picks and places; "
        + "G1, H1 and H1-2 cannot pick (rigid upper body). Everything added here is simulated." }))));

  const shortName = (prompt) => prompt.split(/,| with /)[0].trim().split(/\s+/).slice(-3).join(" ") || "object";
  // What a generated object is: GET /assets carries assets-catalogue.json's kind, real size and mass (assets.CATALOGUE);
  // an uncatalogued one counts as a table when its prompt says so, else it is left out (no real size to scale it to).
  const kindOf = (entry) => entry.kind === "table" || (!entry.kind && /\b(table|desk|workbench)\b/i.test(entry.prompt)) ? "table"
    : entry.kind && entry.longest_m > 0 ? entry.kind : null;  // an office object needs its real size to be placed
  const ON_TABLES = new Set(["keyboard", "monitor", "paper_ream"]);  // office props that stand on a table; the rest on the floor
  const label = (thing) => thing.kind === "table" ? shortName(assetList.find((a) => a.id === thing.asset)?.prompt || "table")
    : thing.kind === "part" ? thing.name.replace("_", " part ") : thing.name.replace(/_/g, " ");
  const labelOf = (name) => name === "floor" ? "floor" : label(things.find((t) => t.name === name) || { kind: "part", name });
  function tasksReady() { runTasks.disabled = saveTasks.disabled = busy || !spawn || !queue.length || !robot.has_policy; }
  function objectButtons() {
    const button = (text, title, spec) => make("button", { type: "button", textContent: text, title, onclick: () => startPlacing(spec) });
    const known = assetList.filter((entry) => kindOf(entry));
    objectsRow.replaceChildren(...known.map((entry) => kindOf(entry) === "table"
      ? button(shortName(entry.prompt), `Place on the floor: ${entry.prompt} (generated object, synthetic)`, { kind: "table", asset: entry.id })
      : button(kindOf(entry).replace(/_/g, " "), `${entry.pick ? "Picks up" : "Prop"}: ${entry.prompt}, ${Math.round(100 * entry.longest_m)} cm, `
        + `${entry.mass_kg} kg (generated object, synthetic)`, { kind: entry.pick ? "item" : "prop", asset: entry.id, assetKind: kindOf(entry), longest: entry.longest_m })),
    ...Object.keys(PARTS).map((color) => button(`${color} part`, `Place a ${color} part (4 x 4 x 6 cm, 0.2 kg) on a table`, { kind: "part", color })));
    if (!known.length) objectsRow.prepend(make("p", { className: "robot-note", textContent: "No generated objects yet: make a table in the Objects tab." }));
  }
  async function environment() {  // studio light for the generated objects' PBR materials, as the Objects tab shows them
    if (!envMap) {
      const { RoomEnvironment } = await import("three/addons/environments/RoomEnvironment.js");
      const pmrem = new THREE.PMREMGenerator(viewer.renderer);
      envMap = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
      pmrem.dispose();
    }
    return envMap;
  }
  const assetModels = {};
  const assetModel = (entry) => (assetModels[entry.id] ??= Promise.all([api(entry.glb, { signal }).then((r) => r.arrayBuffer()), gltfLoader, environment()])
    .then(async ([data, loader, env]) => {
      const scene3d = (await new loader.GLTFLoader().parseAsync(data, "")).scene;
      scene3d.traverse((node) => { if (node.isMesh) { node.material.envMap = env; node.material.envMapIntensity = 0.7; } });
      return scene3d;
    }));
  const shadowMap = (() => {  // a soft contact shadow, so a placed object sits on the scanned floor instead of floating over it
    const c = Object.assign(document.createElement("canvas"), { width: 64, height: 64 }), g = c.getContext("2d");
    const fade = g.createRadialGradient(32, 32, 6, 32, 32, 32);
    fade.addColorStop(0, "rgba(0,0,0,0.5)");
    fade.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = fade;
    g.fillRect(0, 0, 64, 64);
    return new THREE.CanvasTexture(c);
  })();
  async function buildNode(thing) {
    const node = new THREE.Group();
    node.userData.thing = thing;
    if (thing.kind === "table") {
      const entry = assetList.find((a) => a.id === thing.asset);
      if (!entry) throw new Error("its generated object is no longer on the server");
      const mesh = (await assetModel(entry)).clone(true);
      mesh.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(mesh), ext = box.getSize(new THREE.Vector3());
      mesh.position.set(-(box.min.x + box.max.x) / 2, -box.min.y, -(box.min.z + box.max.z) / 2);
      const inner = new THREE.Group();  // stretched to the table's size, as robot_task stretches it (assets.py)
      inner.add(mesh);
      // ponytail: the GLB's highest point is its top here; robot_task fits the top surface by ray casts (assets.load)
      inner.scale.set(thing.size[0] / ext.x, thing.size[2] / ext.y, thing.size[1] / ext.z);
      const shadow = new THREE.Mesh(new THREE.PlaneGeometry(thing.size[0] * 1.5, thing.size[1] * 1.5).rotateX(-Math.PI / 2),
        new THREE.MeshBasicMaterial({ map: shadowMap, transparent: true, depthWrite: false }));
      shadow.position.y = 0.005;
      shadow.userData.shadow = true;
      node.add(inner, shadow);
    } else if (thing.kind === "item" || thing.kind === "prop") {  // an office object at its real size, in MuJoCo body axes
      const entry = assetList.find((a) => a.id === thing.asset);
      if (!entry) throw new Error("its generated object is no longer on the server");
      const mesh = (await assetModel(entry)).clone(true);
      mesh.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(mesh), ext = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
      const s = thing.longest / Math.max(ext.x, ext.y, ext.z);
      const inner = new THREE.Group();  // assets.body_fit: GLB -> body (x = X, y = -Z, z = Y), scaled, centred on its bounds
      inner.matrixAutoUpdate = false;
      // assets.LAY_DOWN: a pen generated standing rests on its side (numpy argmax: the first longest side wins)
      const lay = entry.lie_flat && ext.y > ext.x && ext.y >= ext.z;
      if (lay) inner.matrix.set(s, 0, 0, -s * mid.x, 0, -s, 0, s * mid.y, 0, 0, -s, s * mid.z, 0, 0, 0, 1);
      else inner.matrix.set(s, 0, 0, -s * mid.x, 0, 0, -s, s * mid.z, 0, s, 0, -s * mid.y, 0, 0, 0, 1);
      inner.add(mesh);
      thing.height = r3((lay ? ext.z : ext.y) * s);
      const shadow = new THREE.Mesh(new THREE.PlaneGeometry(ext.x * s * 1.4, (lay ? ext.y : ext.z) * s * 1.4),  // in the body's x-y plane: flat under it
        new THREE.MeshBasicMaterial({ map: shadowMap, transparent: true, depthWrite: false }));
      shadow.position.z = -thing.height / 2 + 0.003;
      shadow.userData.shadow = true;
      node.add(inner, shadow);
    } else {
      node.add(new THREE.Mesh(new THREE.BoxGeometry(...thing.size), new THREE.MeshStandardMaterial({ color: new THREE.Color(...thing.color), roughness: 0.6 })));
    }
    return node;
  }
  function posePlaced(thing) {  // a table stands on the floor at `at`; anything else's `at` is its base, in MuJoCo body axes
    thing.node.position.fromArray(thing.at);
    thing.node.quaternion.setFromAxisAngle(up, thing.yaw || 0);
    if (thing.kind !== "table") {
      thing.node.quaternion.multiply(MJ_AXES);
      thing.node.position.y += (thing.kind === "part" ? thing.size[2] : thing.height) / 2;
    }
  }
  function save() {  // per-viewer convenience: the layout comes back on reload (the episodes carry their own copy)
    try { localStorage.setItem(storeKey, JSON.stringify(things.map(({ node, ...rest }) => rest))); } catch { /* storage blocked */ }
  }
  async function restore() {
    let saved = [];
    try { saved = JSON.parse(localStorage.getItem(storeKey) || "[]"); } catch { saved = []; }
    for (const thing of saved) {
      if (thing.asset && !assetList.some((a) => a.id === thing.asset)) continue;
      if (thing.on && !things.some((t) => t.name === thing.on)) continue;  // its table is gone
      try { thing.node = await buildNode(thing); } catch { continue; }
      if (signal.aborted) return;
      things.push(thing);
      threeScene.add(thing.node);
      posePlaced(thing);
    }
    draw();
  }
  async function addThing(spec, point, on) {
    let n = 1;
    const base = spec.kind === "table" ? "table" : spec.assetKind || spec.color;
    while (things.some((t) => t.name === `${base}_${n}`)) n += 1;
    const thing = { kind: spec.kind, name: `${base}_${n}`, at: point.toArray().map(r3), yaw: 0,
      ...(spec.kind === "table" && { size: TABLE_SIZE }), ...(spec.kind === "part" && { size: PART_SIZE, color: PARTS[spec.color] }),
      ...(spec.asset && { asset: spec.asset }), ...(spec.assetKind && { assetKind: spec.assetKind, longest: spec.longest }), ...(on && { on: on.name }) };
    thing.node = await buildNode(thing);
    things.push(thing);
    threeScene.add(thing.node);
    posePlaced(thing);
    save();
    draw();
    return thing;
  }
  function turnThing(thing, by = Math.PI / 12) {  // parts on a table turn with it
    const center = new THREE.Vector3().fromArray(thing.at);
    for (const item of [thing, ...things.filter((t) => t.on === thing.name)]) {
      item.at = new THREE.Vector3().fromArray(item.at).sub(center).applyAxisAngle(up, by).add(center).toArray().map(r3);
      item.yaw = r3((item.yaw || 0) + by);
      posePlaced(item);
    }
    save();
    draw();
  }
  function removeThing(thing) {
    for (const item of things.filter((t) => t.on === thing.name)) removeThing(item);
    things.splice(things.indexOf(thing), 1);
    threeScene.remove(thing.node);
    save();
    draw();
  }
  function startPlacing(spec) {
    setPlacing(false);
    setGoing(false);
    closeMenu();
    placingThing = spec;
    root.dataset.placing = "on";
    const what = spec.assetKind ? spec.assetKind.replace(/_/g, " ") : `${spec.color} part`;
    say(spec.kind === "table" ? "Click open floor for the table (1.0 x 0.6 m, 0.75 m high). Turn it from its menu (Click tasks)."
      : onFloor(spec) ? `Click open floor for the ${what}.` : `Click a table top for the ${what}.`);
  }
  const onFloor = (spec) => spec.kind === "table" || (spec.kind === "prop" && !ON_TABLES.has(spec.assetKind));
  function pickAt(event) {  // what a click hits: the nearest placed thing, else the floor ({thing, point}), or null
    ray.setFromCamera(ndc(event), camera);
    const hit = ray.intersectObjects(things.map((t) => t.node), true).find((h) => !h.object.userData.shadow);
    if (hit) {
      let node = hit.object;
      while (node && !node.userData.thing) node = node.parent;
      return { thing: node.userData.thing, point: hit.point.clone() };
    }
    const floor = ray.ray.intersectPlane(new THREE.Plane(up, -floorY), new THREE.Vector3());
    return floor && floor.distanceTo(camera.position) <= 40 ? { thing: null, point: floor } : null;
  }
  async function placeAt(event) {
    const spec = placingThing, hit = pickAt(event);
    if (!hit) return say("That click doesn't reach the floor; click lower in the view.");
    if (!onFloor(spec) && hit.thing?.kind !== "table") return say("Click the top of a table: T2 reaches 0.7-1 m high, not the floor.");
    if (onFloor(spec) && hit.thing) return say("Click open floor for it.");
    placingThing = null;
    root.dataset.placing = "off";
    try {
      const thing = await addThing(spec, onFloor(spec) ? hit.point.setY(floorY) : hit.point, onFloor(spec) ? null : hit.thing);
      say(`Placed the ${label(thing)}. Turn on Click tasks, then click it for what ${robot.name} can do.`);
    } catch (error) { if (!signal.aborted) say(`Couldn't place it: ${error.message}`); }
  }

  function holding() {  // which part each hand holds once the queued steps have run
    const hold = { right: null, left: null };
    for (const { step } of queue) {
      if (step.pick) hold[step.hand] = step.pick;
      if (step.place) hold[step.hand] = null;
      if (step.release) hold[step.release] = null;
    }
    return hold;
  }
  function enqueue(step, text, meta = {}) {
    queue.push({ step, text, meta, result: null });
    renderQueue();
  }
  function promptOf() {  // the queue in words: a pick and the place after it read as one "put ... on ..."
    const parts = [];
    for (let i = 0; i < queue.length; i++) {
      const { step } = queue[i], next = queue[i + 1];
      if (step.pick && next?.step.place && next.meta.part === step.pick) { parts.push(`put the ${labelOf(step.pick)} on the ${labelOf(next.meta.table)}`); i++; }
      else parts.push(queue[i].text.charAt(0).toLowerCase() + queue[i].text.slice(1));
    }
    const text = parts.join(", then ");
    return text ? `${text.charAt(0).toUpperCase()}${text.slice(1)}.` : "";
  }
  function renderQueue() {
    queueList.replaceChildren(...queue.map((item, i) => {
      const remove = make("button", { type: "button", textContent: "×", title: "Remove this step and the ones after it",
        onclick: () => { queue.splice(i); renderQueue(); } });
      remove.setAttribute("aria-label", `Remove step ${i + 1} and the steps after it`);
      const mark = item.result ? make("span", { className: item.result.ok ? "ok" : "bad",
        textContent: item.result.ok ? " ✓" : ` ✗ ${item.result.reason || "not run"}` }) : "";
      return make("li", {}, item.text, mark, remove);
    }));
    if (!promptEdited) promptField.value = promptOf();
    tasksReady();
  }
  function actions(hit) {  // [text, do it, why not (or null)] for a click on a part, a table or the floor
    const hold = holding(), hands = ["right", "left"].filter((h) => (robot.grippers || []).includes(h));
    const noArm = !REACHING.has(robot.id) || !hands.length ? `${robot.name} can't pick or place (no reaching arm in its walking model)` : null;
    const walks = robot.has_policy ? null : `${robot.name} has no walking policy here`;
    const point = hit.point.toArray().map(r3), where = `(${hit.point.x.toFixed(1)}, ${hit.point.z.toFixed(1)})`;
    const out = [];
    if (hit.thing?.kind === "prop") {  // fixed: the robot works around it; only turning or removing it
      out.push(["Nothing to do with it", () => {}, "a prop: the robot works around it"]);
    } else if (hit.thing?.kind === "part" || hit.thing?.kind === "item") {
      const held = Object.values(hold).includes(hit.thing.name);
      for (const hand of hands.length ? hands : ["right"]) {
        out.push([`Pick up with the ${hand} hand`, () => enqueue({ pick: hit.thing.name, hand }, `Pick up the ${label(hit.thing)} (${hand} hand)`),
          noArm || (held ? "already picked up" : hold[hand] ? `the ${hand} hand holds the ${labelOf(hold[hand])}` : null)]);
      }
    } else if (hit.thing?.kind === "table") {
      for (const hand of hands) {
        if (hold[hand]) out.push([`Put the ${labelOf(hold[hand])} here`, () => enqueue({ place: point, hand },
          `Put the ${labelOf(hold[hand])} on the ${label(hit.thing)} (${hand} hand)`, { part: hold[hand], table: hit.thing.name }), noArm]);
      }
      if (!out.length) out.push(["Put a part here", () => {}, "pick up a part first"]);
    } else {
      out.push(["Walk here", () => enqueue({ go: point }, `Walk to ${where}`), walks]);
      for (const hand of hands) {
        if (hold[hand]) {
          out.push([`Drop the ${labelOf(hold[hand])} here`, () => {
            const part = hold[hand];
            enqueue({ go: point }, `Walk to ${where}`);
            enqueue({ release: hand }, `Drop the ${labelOf(part)} (${hand} hand)`, { part, table: "floor" });
          }, walks]);
        }
      }
      out.push(["Turn to face here", () => enqueue({ face: point }, `Turn to face ${where}`), walks]);
    }
    if (hit.thing) {
      const fixed = queue.length ? "clear the tasks first (they use where things are)" : null;
      out.push(["Turn it 15°", () => turnThing(hit.thing), fixed], ["Remove it", () => removeThing(hit.thing), fixed]);
    }
    return out;
  }
  function closeMenu() { menu?.remove(); menu = null; }
  function openMenu(event, hit) {
    closeMenu();
    const items = actions(hit);
    menu = make("div", { className: "robot-menu" }, make("p", {}, hit.thing ? `The ${label(hit.thing)}` : "Floor"),
      ...items.map(([text, act, why]) => make("button", { type: "button", textContent: why ? `${text} (${why})` : text, disabled: Boolean(why),
        onclick: () => { closeMenu(); act(); canvas.focus?.(); } })));
    menu.setAttribute("role", "menu");
    menu.querySelectorAll("button").forEach((b) => b.setAttribute("role", "menuitem"));
    menu.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeMenu(); e.stopPropagation(); } });
    menu.style.left = `${Math.max(0, Math.min(event.offsetX, canvas.clientWidth - 290))}px`;
    menu.style.top = `${Math.max(0, Math.min(event.offsetY, canvas.clientHeight - 44 * items.length - 40))}px`;
    root.append(menu);
    menu.querySelector("button:not(:disabled)")?.focus();
  }
  function setTasking(on) {
    tasking = on;
    tasksButton.setAttribute("aria-pressed", String(on));
    if (!on) return closeMenu();
    setPlacing(false);
    setGoing(false);
    placingThing = null;
    root.dataset.placing = "off";
    say(spawn ? "Click a part, a table or the floor for what the robot can do there." : "Place the robot first, then click things for tasks.");
  }
  async function runQueue(saveEpisode) {
    if (busy || !spawn || !queue.length) return;
    const goal = {};
    for (const { meta } of queue) if (meta.part) goal[meta.part] = meta.table;
    const handling = queue.filter((q) => q.step.pick || q.step.place).length;
    const plan = { robot: robot.id, spawn: spawn.toArray().map(r3), yaw: r3(yaw), seconds: Math.min(600, 30 + 50 * handling + 30 * (queue.length - handling)),
      objects: [...things.filter((t) => t.kind === "table").map((t) => ({ name: t.name, fixed: true, kind: "table", asset: t.asset, at: t.at, size: t.size, yaw: t.yaw })),
        ...things.filter((t) => t.kind === "prop").map((t) => ({ name: t.name, fixed: true, kind: t.assetKind, asset: t.asset, longest_m: t.longest,
          ...(t.on && { on: t.on }), at: t.at, yaw: t.yaw })),
        ...things.filter((t) => t.kind === "part").map((t) => ({ name: t.name, ...(t.on && { on: t.on }), at: t.at, size: t.size, mass: 0.2, color: t.color, yaw: t.yaw })),
        ...things.filter((t) => t.kind === "item").map((t) => ({ name: t.name, kind: t.assetKind, asset: t.asset, longest_m: t.longest,
          ...(t.on && { on: t.on }), at: t.at, yaw: t.yaw }))],
      steps: queue.map((q) => q.step), ...(Object.keys(goal).length && { goal }) };
    const body = saveEpisode ? { plan, dataset: datasetField.value.trim(), prompt: promptField.value.trim() } : { plan };
    if (saveEpisode && !body.prompt) return say("Write a prompt for the episode first (it becomes its task).");
    const entry = robot, started = performance.now();
    busy = place.disabled = picker.disabled = true;
    ready();
    closeMenu();
    const clock = setInterval(() => say(`Simulating ${queue.length} tasks for ${entry.name} on the server (CPU MuJoCo)`
      + `${queued ? " once the robot run already going there ends" : ""}… ${Math.round((performance.now() - started) / 1000)} s`), 500);
    try {
      const result = await post(body, "robot_task");  // waits out another run (409) like placing does
      const o = result.outcome;
      queue.forEach((q, i) => { q.result = o.steps[i] || { ok: false, reason: "not run" }; });
      renderQueue();
      const data = await (await api(result.files["rollout.json"], { signal })).json();
      if (signal.aborted) return;
      startPlayback(data);
      const failed = o.steps.find((s) => !s.ok);
      const goals = Object.entries(o.goal || {}).map(([name, g]) => `${labelOf(name)} ${g.ok ? "is on" : "is not on"} the ${labelOf(g.want)}`).join(", ");
      say(`${o.robot_name}: ${o.success ? "all tasks done" : `stopped: ${failed?.reason || (o.fell ? `fell at ${o.fell_at_s} s` : "a part is not where it should be")}`}`
        + `${goals ? ` · ${goals}` : ""} · ${o.ended_at_s} s simulated`
        + `${result.dataset ? ` · saved as episode ${result.dataset.episode} of ${result.dataset.name}; its head video ${result.dataset.video}` : ""} (synthetic data)`);
    } catch (error) {
      if (!signal.aborted) say(`Tasks failed: ${error.message}`);
    } finally {
      clearInterval(clock);
      busy = place.disabled = picker.disabled = false;
      ready();
    }
  }
  tasksButton.onclick = () => setTasking(!tasking);
  clearTasks.onclick = () => { queue.length = 0; promptEdited = false; stopRollout(); renderQueue(); draw(); };
  promptField.oninput = () => { promptEdited = Boolean(promptField.value.trim()); };
  runTasks.onclick = () => runQueue(false);
  saveTasks.onclick = () => runQueue(true);
  objectButtons();
  api("/assets", { signal }).then((r) => (r.ok ? r.json() : { assets: [] })).then((data) => { assetList = data.assets || []; objectButtons(); return restore(); })
    .catch(() => {});

  picker.onchange = () => choose(picker.value);
  place.onclick = () => setPlacing(!placing);
  left.onclick = () => turn(Math.PI / 12);
  right.onclick = () => turn(-Math.PI / 12);
  run.onclick = () => simulate();
  follow.onclick = () => simulate("route");
  go.onclick = () => setGoing(!going);
  play.onclick = () => setPlaying(!playing);
  scrub.oninput = () => { setPlaying(false); show(Number(scrub.value)); };
  onAbort(signal, () => {
    closeMenu();
    cancelAnimationFrame(raf);
    window.removeEventListener("keydown", keys);
    for (const [name, fn] of Object.entries(intercept)) canvas.removeEventListener(name, fn, { capture: true });
  });
  tick();
  choose(robot.id);
  return panel;
}
