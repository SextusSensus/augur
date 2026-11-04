const $ = (selector) => document.querySelector(selector);
const shell = $('#splat-shell');
const stage = $('#splat-stage');
const empty = $('#splat-empty');
const progress = $('#splat-progress');
const keys = new Set();
let engine;
let viewer;
let THREE;
let threeScene;
let panoramaShell;
let sceneObjectUrl;
let startPose = JSON.parse(localStorage.getItem('aetheria:splat-start') || 'null');
let boundaryTimer;
let mode = 'orbit';
let yaw = 0;
let pitch = 0;
let sceneUp = [0, 1, 0];

const defaultPose = { position: [0, 1.6, 3], target: [0, 1.4, 0], fov: 82 };

function pose() {
  if (!viewer?.camera) return startPose || defaultPose;
  const target = viewer.controls?.target;
  return {
    position: viewer.camera.position.toArray(),
    target: target ? target.toArray() : [0, 1.4, 0],
    fov: viewer.camera.fov,
  };
}

function applyPose(next = startPose || defaultPose) {
  if (!viewer?.camera) return;
  viewer.camera.up.fromArray(sceneUp);
  viewer.camera.position.fromArray(next.position);
  viewer.camera.fov = next.fov || 82;
  viewer.camera.updateProjectionMatrix();
  viewer.controls?.target.fromArray(next.target || [0, 1.4, 0]);
  viewer.controls?.update();
  $('#splat-fov').value = viewer.camera.fov;
  $('#splat-fov-value').value = `${Math.round(viewer.camera.fov)}°`;
}

function setProgress(percent, message) {
  progress.hidden = false;
  $('#splat-percent').textContent = `${Math.round(percent)}%`;
  $('#splat-bar').style.width = `${Math.max(2, percent)}%`;
  $('#splat-status').textContent = message;
}

async function ensureViewer() {
  if (viewer) return viewer;
  setProgress(3, 'Starting spatial renderer');
  engine = await import('https://esm.sh/@mkkellogg/gaussian-splats-3d@0.4.7?bundle');
  THREE = await import('https://esm.sh/three@0.185.1/es2022/three.mjs');
  threeScene = new THREE.Scene();
  viewer = new engine.Viewer({
    rootElement: stage,
    threeScene,
    cameraUp: sceneUp,
    initialCameraPosition: (startPose || defaultPose).position,
    initialCameraLookAt: (startPose || defaultPose).target,
    sharedMemoryForWorkers: false,
    gpuAcceleratedSort: false,
    halfPrecisionCovariancesOnGPU: true,
    sphericalHarmonicsDegree: 2,
    renderMode: engine.RenderMode.Always,
    sceneRevealMode: engine.SceneRevealMode.Gradual,
  });
  viewer.start();
  applyPose();
  return viewer;
}

async function setFarField(panoramaUrl, settings = {}) {
  if (!panoramaUrl || !threeScene || !THREE) return;
  if (panoramaShell) {
    threeScene.remove(panoramaShell);
    panoramaShell.geometry.dispose();
    panoramaShell.material.map?.dispose();
    panoramaShell.material.dispose();
  }
  const texture = await new THREE.TextureLoader().loadAsync(panoramaUrl);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = THREE.RepeatWrapping;
  texture.repeat.x = -1;
  texture.offset.x = 1;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.anisotropy = Math.min(8, viewer.renderer?.capabilities?.getMaxAnisotropy?.() || 1);
  panoramaShell = new THREE.Mesh(
    new THREE.SphereGeometry(settings.radius || 35, 128, 64),
    new THREE.MeshBasicMaterial({ map: texture, side: THREE.BackSide, depthWrite: true, toneMapped: false }),
  );
  panoramaShell.position.fromArray(settings.center || [0, 0, 0]);
  panoramaShell.rotation.y = settings.rotationY || 0;
  panoramaShell.renderOrder = -10;
  threeScene.add(panoramaShell);
}

async function loadScene(url, previewUrl, manifestUrl) {
  if (!url) return;
  shell.focus();
  empty.hidden = true;
  setProgress(8, 'Opening splat stream');
  try {
    if (!url.startsWith('blob:')) {
      const check = await fetch(url, { method: 'HEAD' });
      if (!check.ok) throw new Error(`Scene file returned HTTP ${check.status}`);
    }
    let manifest;
    if (manifestUrl) {
      const response = await fetch(manifestUrl);
      if (response.ok) {
        manifest = await response.json();
        if (manifest.panorama_url) {
          window.dispatchEvent(new CustomEvent('aetheria:panorama-ready', {
            detail: { url: manifest.panorama_url },
          }));
        }
        startPose = manifest.start || startPose;
        sceneUp = manifest.coordinate_system?.up || sceneUp;
        if (manifest.movement) {
          $('#bound-x').value = manifest.movement.radius || 1.25;
          $('#bound-z').value = manifest.movement.radius || 1.25;
          $('#bound-y').value = manifest.movement.vertical || .35;
        }
      }
    }
    const active = await ensureViewer();
    await setFarField(manifest?.panorama_url || previewUrl, manifest?.far_field);
    if (active.getSceneCount?.() > 0) await active.removeSplatScene(0, true);
    let shown = 8;
    const pulse = setInterval(() => {
      shown = Math.min(92, shown + (shown < 60 ? 4 : 1));
      setProgress(shown, shown < 60 ? 'Streaming world data' : 'Building spatial scene');
    }, 350);
    // Load the full-density PLY progressively. The former 65k preview was fast,
    // but it stayed active and made completed worlds look blurred. The full PLY
    // streams incrementally without paying for a second scene or spatial sort.
    await active.addSplatScene(url, {
      progressiveLoad: true,
      showLoadingUI: false,
      splatAlphaRemovalThreshold: 5,
    });
    clearInterval(pulse);
    setProgress(100, 'Scene ready');
    $('#splat-render-state').textContent = 'Scene ready';
    const sourceName = decodeURIComponent(url.split('/').pop().replace(/\.(ply|splat|ksplat)$/i, ''));
    const cleanName = sourceName
      .replace(/\b(?:worldgen|qwen360|qwen|sharp|hunyuan|flux|diffusion|da-?2)\b/gi, '')
      .replace(/[-_]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
    $('#splat-world-name').textContent = cleanName || 'Aetheria world';
    setTimeout(() => { progress.hidden = true; }, 900);
    applyPose();
  } catch (error) {
    setProgress(100, `Unable to load scene: ${error.message}`);
    empty.hidden = false;
    $('#splat-render-state').textContent = 'Load failed';
  }
}

function bounds() {
  return [Number($('#bound-x').value), Number($('#bound-y').value), Number($('#bound-z').value)];
}

function move(delta) {
  if (!viewer?.camera) return;
  const anchor = (startPose || defaultPose).position;
  const before = viewer.camera.position.clone();
  viewer.camera.position.add(delta);
  viewer.controls?.target.add(delta);
  const limits = bounds();
  let clamped = false;
  ['x', 'y', 'z'].forEach((axis, index) => {
    const value = Math.max(anchor[index] - limits[index], Math.min(anchor[index] + limits[index], viewer.camera.position[axis]));
    if (value !== viewer.camera.position[axis]) clamped = true;
    viewer.camera.position[axis] = value;
  });
  if (clamped) {
    const correction = viewer.camera.position.clone().sub(before).sub(delta);
    viewer.controls?.target.add(correction);
    $('#splat-boundary-warning').hidden = false;
    clearTimeout(boundaryTimer);
    boundaryTimer = setTimeout(() => { $('#splat-boundary-warning').hidden = true; }, 700);
  }
  viewer.controls?.update();
}

let previous = performance.now();
function navigationFrame(now) {
  const dt = Math.min(.04, (now - previous) / 1000); previous = now;
  if (viewer?.camera && keys.size) {
    const speed = (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 4.5 : 1.8) * dt;
    const Vector3 = viewer.camera.position.constructor;
    const forward = viewer.camera.getWorldDirection(new Vector3()); forward.y = 0; forward.normalize();
    const right = new Vector3().crossVectors(forward, viewer.camera.up).normalize().negate();
    const delta = new Vector3();
    if (keys.has('KeyW')) delta.addScaledVector(forward, speed);
    if (keys.has('KeyS')) delta.addScaledVector(forward, -speed);
    if (keys.has('KeyA')) delta.addScaledVector(right, -speed);
    if (keys.has('KeyD')) delta.addScaledVector(right, speed);
    if (keys.has('KeyQ')) delta.y -= speed;
    if (keys.has('KeyE')) delta.y += speed;
    if (delta.lengthSq()) move(delta);
    const p = viewer.camera.position;
    $('#splat-position').textContent = `X ${p.x.toFixed(1)} · Y ${p.y.toFixed(1)} · Z ${p.z.toFixed(1)}`;
  }
  requestAnimationFrame(navigationFrame);
}
requestAnimationFrame(navigationFrame);

shell.addEventListener('keydown', (event) => { if (/^(Key[WASDQE]|Shift)/.test(event.code)) { keys.add(event.code); event.preventDefault(); } });
shell.addEventListener('keyup', (event) => keys.delete(event.code));
shell.addEventListener('blur', () => keys.clear());
shell.addEventListener('pointerdown', () => shell.focus());
$('#splat-load-url').addEventListener('click', () => loadScene($('#splat-url').value.trim()));
$('#splat-file').addEventListener('change', (event) => {
  const file = event.target.files[0]; if (!file) return;
  if (sceneObjectUrl) URL.revokeObjectURL(sceneObjectUrl);
  sceneObjectUrl = URL.createObjectURL(file); loadScene(sceneObjectUrl);
});
$('#splat-save-camera').addEventListener('click', () => {
  startPose = pose(); localStorage.setItem('aetheria:splat-start', JSON.stringify(startPose));
  $('#splat-status').textContent = 'Starting camera saved';
});
$('#splat-reset-camera').addEventListener('click', () => applyPose());
$('#splat-fullscreen').addEventListener('click', async () => {
  if (!document.fullscreenElement) await shell.requestFullscreen(); else await document.exitFullscreen();
});
function setMode(next) {
  mode = next;
  shell.classList.toggle('walk-mode', mode === 'walk');
  $('#mode-orbit').classList.toggle('active', mode === 'orbit');
  $('#mode-walk').classList.toggle('active', mode === 'walk');
  if (viewer?.controls) viewer.controls.enabled = mode === 'orbit';
  if (mode === 'walk' && viewer?.camera) {
    yaw = viewer.camera.rotation.y; pitch = viewer.camera.rotation.x;
  }
}
function enterImmersive() { shell.classList.add('immersive'); $('#splat-exit').hidden = false; shell.focus(); viewer?.renderer?.setSize(innerWidth, innerHeight); }
function exitImmersive() { shell.classList.remove('immersive'); $('#splat-exit').hidden = true; document.exitPointerLock?.(); setTimeout(() => viewer?.renderer?.setSize(stage.clientWidth, stage.clientHeight), 0); }
$('#mode-orbit').addEventListener('click', () => setMode('orbit'));
$('#mode-walk').addEventListener('click', () => setMode('walk'));
$('#enter-world').addEventListener('click', enterImmersive);
$('#splat-exit').addEventListener('click', exitImmersive);
shell.addEventListener('click', async () => {
  if (mode !== 'walk' || !shell.classList.contains('immersive') || !viewer || document.pointerLockElement === shell || !shell.requestPointerLock) return;
  try { await shell.requestPointerLock(); }
  catch { shell.classList.remove('pointer-active'); }
});
document.addEventListener('pointerlockchange', () => shell.classList.toggle('pointer-active', document.pointerLockElement === shell));
document.addEventListener('mousemove', (event) => {
  if (mode !== 'walk' || document.pointerLockElement !== shell || !viewer?.camera) return;
  yaw -= event.movementX * .0022; pitch = Math.max(-1.45, Math.min(1.45, pitch - event.movementY * .0022));
  viewer.camera.rotation.set(pitch, yaw, 0, 'YXZ');
});
window.addEventListener('resize', () => { if (shell.classList.contains('immersive')) viewer?.renderer?.setSize(innerWidth, innerHeight); });
$('#splat-fov').addEventListener('input', (event) => {
  const value = Number(event.target.value); $('#splat-fov-value').value = `${value}°`;
  if (viewer?.camera) { viewer.camera.fov = value; viewer.camera.updateProjectionMatrix(); }
});
window.addEventListener('aetheria:splat-ready', (event) => { $('#splat-url').value = event.detail.url; loadScene(event.detail.url, event.detail.previewUrl, event.detail.manifestUrl); });

const initialSplat = new URLSearchParams(location.search).get('splat');
const initialManifest = new URLSearchParams(location.search).get('manifest');
const initialPreviewSplat = new URLSearchParams(location.search).get('previewSplat');
if (initialSplat) { $('#splat-url').value = initialSplat; loadScene(initialSplat, initialPreviewSplat, initialManifest); }
