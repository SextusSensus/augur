// 3D viewers for the Augur dashboard (local/dashboard.html loads this on first use).
// Each viewer draws a downloaded file (a Blob) into `stage` and returns { reset(), level() }. The caller
// aborts `signal` on close, on a switch and after a failed load; that frees the renderer, workers and GPU
// context at once, because the same GPU runs the jobs. local/server.py ships this file in viewer.zip too.
// `scene` is reconstruction.json (or the same fields): viewer_camera {position, look_at, up, fov} and "up".
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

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

/** Gaussian splats with @mkkellogg/gaussian-splats-3d. format: "ply" (3DGS PLY) or "splat" (antimatter15).
 * The library loads both formats as stored (no axis flip); only its default camera up, [0, 1, 0], is
 * replaced here by the scene's world up. */
export async function splat(stage, blob, { format, scene, signal }) {
  const GS = await import("@mkkellogg/gaussian-splats-3d");
  signal.throwIfAborted();
  const home = homeOf(scene);
  const root = stage.appendChild(document.createElement("div"));
  root.className = "viewer-root";
  const viewer = new GS.Viewer({
    rootElement: root, cameraUp: home.up, initialCameraPosition: home.position, initialCameraLookAt: home.target,
    sharedMemoryForWorkers: false,  // SharedArrayBuffer needs cross-origin isolation, which this page does not have
    gpuAcceleratedSort: false, antialiased: true,
  });
  const renderer = viewer.renderer;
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
  let onError;
  const crashed = new Promise((_, reject) => {
    onError = (event) => { if (String(event.filename).includes("gaussian-splats-3d")) reject(event.error || new Error(event.message)); };
    window.addEventListener("error", onError);
  });
  try {
    await Promise.race([crashed, viewer.addSplatScene(url, {
      format: format === "ply" ? GS.SceneFormat.Ply : GS.SceneFormat.Splat,
      splatAlphaRemovalThreshold: 1, showLoadingUI: false,
    })]);
  } finally {
    window.removeEventListener("error", onError);
  }
  signal.throwIfAborted();
  URL.revokeObjectURL(url);  // the viewer holds its own copy of the splats now
  if (home.fov) { viewer.camera.fov = home.fov; viewer.camera.updateProjectionMatrix(); }
  viewer.start();
  const settle = () => {
    viewer.transitioningCameraTarget = false;  // a click on a splat glides the target there
    viewer.controls.clearDampedRotation();  // leftover drag momentum would carry on past the reset
    viewer.controls.clearDampedPan();
  };
  return {
    camera: viewer.camera, controls: viewer.controls,
    reset() {
      settle();
      viewer.camera.up.fromArray(home.up);
      viewer.camera.position.fromArray(home.position);
      viewer.controls.target.fromArray(home.target);
      viewer.controls.update();
      viewer.forceRenderNextFrame();
    },
    level() {
      settle();
      levelView(viewer.camera, viewer.controls, home.up);
      viewer.forceRenderNextFrame();
    },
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
  renderer.setAnimationLoop(() => {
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
    renderer, scene, camera,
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
export async function points(stage, blob, { scene, signal }) {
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
