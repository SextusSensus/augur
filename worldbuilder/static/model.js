import * as THREE from 'https://esm.sh/three@0.185.1/es2022/three.mjs';
import { OrbitControls } from 'https://esm.sh/three@0.185.1/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'https://esm.sh/three@0.185.1/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'https://esm.sh/three@0.185.1/examples/jsm/environments/RoomEnvironment.js';

const $ = selector => document.querySelector(selector);
let mode = 'text', jobId, abort, renderer, scene, camera, controls, objectUrl, assetRadius = 1;
const generatedModels = [];
let sampleImageFile;

document.querySelectorAll('[data-mode]').forEach(button => button.onclick = () => {
  mode = button.dataset.mode;
  document.querySelectorAll('[data-mode]').forEach(item => item.classList.toggle('active', item === button));
  document.querySelectorAll('[data-panel]').forEach(panel => { panel.hidden = panel.dataset.panel !== mode; });
});

function progress(value, message) {
  $('#object-progress').hidden = false;
  $('#object-percent').textContent = `${value}%`;
  $('#object-bar').style.width = `${value}%`;
  $('#object-status').textContent = message;
}

async function readStream(response) {
  if (!response.ok) throw new Error(await response.text());
  const reader = response.body.getReader(), decoder = new TextDecoder(); let buffer = '';
  while (true) {
    const { value, done } = await reader.read(); if (done) break;
    buffer += decoder.decode(value, { stream: true }); const lines = buffer.split('\n'); buffer = lines.pop();
    for (const line of lines) if (line.trim()) {
      const item = JSON.parse(line); if (item.id) jobId = item.id;
      progress(item.progress, item.message);
      if (item.type === 'error') throw new Error(item.message);
      if (item.delivery_url) await showModel(item.delivery_url);
    }
  }
}

$('#object-form').onsubmit = async event => {
  event.preventDefault(); const data = new FormData(); data.set('quality', $('#object-quality').value); let path;
  if (mode === 'text') { path = '/api/models/text'; data.set('prompt', $('#object-prompt').value); }
  else if (mode === 'image') { path = '/api/models/image'; const image = $('#object-image').files[0] || sampleImageFile; if (!image) { progress(0, 'Choose an image before creating the object'); return; } data.set('image', image); }
  else { path = '/api/models/scan'; const files = [...$('#object-scan').files]; if (!files.length) { progress(0, 'Choose an orbit video or overlapping photos first'); return; } files.forEach(file => data.append('files', file)); }
  abort = new AbortController();
  try { await readStream(await fetch(path, { method: 'POST', body: data, signal: abort.signal })); }
  catch (error) { if (error.name !== 'AbortError') progress(100, error.message); }
};

$('#object-cancel').onclick = () => { if (jobId) fetch(`/api/models/jobs/${jobId}`, { method: 'DELETE' }); abort?.abort(); progress(100, 'Cancelling'); };
$('#use-sample-image').onclick = async () => {
  const blob = await fetch('/static/sample-teapot.jpg').then(response => response.blob());
  sampleImageFile = new File([blob], 'sample-teapot.jpg', { type: 'image/jpeg' });
  $('#image-drop-title').textContent = 'Sample teapot selected';
  $('#image-drop-detail').textContent = 'Ready to reconstruct as a textured 3D model';
  showImagePreview(sampleImageFile);
};
function showImagePreview(file) {
  if (!file) return;
  const preview = $('#image-upload-preview');
  if (preview.src?.startsWith('blob:')) URL.revokeObjectURL(preview.src);
  preview.src = URL.createObjectURL(file); preview.hidden = false;
  $('#image-drop-title').textContent = file.name;
  $('#image-drop-detail').textContent = `${(file.size / 1024 / 1024).toFixed(1)} MB · ready to reconstruct`;
}
$('#object-image').onchange = event => { sampleImageFile = undefined; showImagePreview(event.target.files[0]); };
const imageDropzone = $('#image-dropzone');
for (const type of ['dragenter', 'dragover']) imageDropzone.addEventListener(type, event => { event.preventDefault(); imageDropzone.classList.add('dragging'); });
for (const type of ['dragleave', 'drop']) imageDropzone.addEventListener(type, event => { event.preventDefault(); imageDropzone.classList.remove('dragging'); });
imageDropzone.addEventListener('drop', event => {
  const file = [...event.dataTransfer.files].find(item => item.type.startsWith('image/'));
  if (!file) { progress(0, 'Drop a PNG, JPEG or WebP image'); return; }
  const transfer = new DataTransfer(); transfer.items.add(file); $('#object-image').files = transfer.files;
  sampleImageFile = undefined; showImagePreview(file);
});

function initializeViewer() {
  if (renderer) return;
  const stage = $('#object-stage'); scene = new THREE.Scene(); scene.background = new THREE.Color(0x09090a);
  camera = new THREE.PerspectiveCamera(45, 1, .01, 100); camera.position.set(2, 1.4, 2.5);
  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.25;
  const environmentGenerator = new THREE.PMREMGenerator(renderer);
  scene.environment = environmentGenerator.fromScene(new RoomEnvironment(), .04).texture;
  environmentGenerator.dispose();
  stage.append(renderer.domElement); controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.enablePan = true;
  scene.add(new THREE.GridHelper(8, 16, 0x34343a, 0x1b1b1e));
  scene.add(new THREE.HemisphereLight(0xf7f9ff, 0x303036, 2.8));
  const key = new THREE.DirectionalLight(0xfff4e8, 4.2); key.position.set(4, 6, 5); scene.add(key);
  const fill = new THREE.DirectionalLight(0xdce8ff, 2.4); fill.position.set(-4, 2.5, 3); scene.add(fill);
  const rim = new THREE.DirectionalLight(0xffffff, 2.8); rim.position.set(1, 4, -5); scene.add(rim);
  const front = new THREE.PointLight(0xffffff, 18, 12, 2); front.position.set(0, 1.5, 3.5); scene.add(front);
  const resize = () => { const width = stage.clientWidth, height = stage.clientHeight; renderer.setSize(width, height, false); camera.aspect = width / height; camera.updateProjectionMatrix(); };
  new ResizeObserver(resize).observe(stage); (function draw() { controls.update(); renderer.render(scene, camera); requestAnimationFrame(draw); })();
}

function setView(view) {
  if (!camera) return; const radius = assetRadius * 1.8;
  const positions = { front: [0, assetRadius * .65, radius], right: [radius, assetRadius * .65, 0], back: [0, assetRadius * .65, -radius], left: [-radius, assetRadius * .65, 0], frame: [radius, assetRadius * .9, radius] };
  camera.position.fromArray(positions[view] || positions.frame); controls.target.set(0, assetRadius * .45, 0); controls.update();
}

async function showModel(deliveryUrl) {
  progress(96, 'Transferring object securely to this browser');
  const response = await fetch(deliveryUrl, { cache: 'no-store' }); if (!response.ok) throw new Error(await response.text());
  const blob = await response.blob(); objectUrl = URL.createObjectURL(blob);
  const promptName = $('#object-prompt').value.trim().split(/\s+/).slice(0, 5).join(' ');
  const sourceName = mode === 'text' ? (promptName || 'Described object') : (mode === 'image' ? ($('#object-image').files[0]?.name || sampleImageFile?.name || 'Uploaded image') : 'Scanned object');
  const model = { name: `${generatedModels.length + 1}. ${sourceName}`, url: objectUrl };
  generatedModels.push(model);
  const option = document.createElement('option'); option.value = String(generatedModels.length - 1); option.textContent = model.name; $('#object-model-select').append(option); $('#object-model-select').value = option.value;
  await loadStoredModel(model);
  progress(100, 'Object is ready in this browser · Cloud copy deleted'); $('#object-result').scrollIntoView({ behavior: 'smooth' });
}

async function loadStoredModel(model) {
  if (!model) return; objectUrl = model.url;
  $('#object-model-picker').hidden = false; $('#object-viewer-empty').hidden = true; $('#object-viewer-title').textContent = model.name.replace(/^\d+\.\s*/, ''); $('#download-glb').href = objectUrl; $('#download-glb').classList.remove('disabled'); $('#download-glb').setAttribute('aria-disabled', 'false'); initializeViewer();
  scene.children.filter(item => item.userData.asset).forEach(item => scene.remove(item));
  const gltf = await new GLTFLoader().loadAsync(objectUrl); const asset = gltf.scene; asset.userData.asset = true; scene.add(asset);
  const box = new THREE.Box3().setFromObject(asset), size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
  asset.position.sub(center); asset.position.y += size.y / 2; assetRadius = Math.max(size.x, size.y, size.z); setView('frame');
}

document.querySelectorAll('[data-view]').forEach(button => button.onclick = () => setView(button.dataset.view));
$('#object-fullscreen').onclick = () => $('#object-viewer').requestFullscreen();
$('#object-model-select').onchange = () => loadStoredModel(generatedModels[Number($('#object-model-select').value)]);
initializeViewer();
const recoveryDelivery = new URLSearchParams(location.search).get('delivery');
if (recoveryDelivery?.startsWith('/api/models/delivery/') || recoveryDelivery?.startsWith('/static/recovery-')) showModel(recoveryDelivery).catch(error => progress(100, error.message));
window.addEventListener('beforeunload', () => generatedModels.forEach(model => URL.revokeObjectURL(model.url)));
