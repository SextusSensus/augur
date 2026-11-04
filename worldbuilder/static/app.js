import * as THREE from 'https://esm.sh/three@0.185.1/es2022/three.mjs';

const $ = (selector) => document.querySelector(selector);
const form = $('#form');
const progress = $('#progress');
const viewer = $('#viewer');
const generate = $('#generate');
const cancel = $('#cancel');
let controller;
let activeJobId;
let panoramaViewer;
let latestPanoramaUrl;

class PanoramaViewer {
  constructor(canvas) {
    this.canvas = canvas;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(72, 1, 0.1, 1100);
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.lon = 0; this.lat = 0; this.fov = 72; this.dragging = false;
    const geometry = new THREE.SphereGeometry(500, 96, 64);
    geometry.scale(-1, 1, 1);
    this.material = new THREE.MeshBasicMaterial({ color: 0x111111 });
    this.scene.add(new THREE.Mesh(geometry, this.material));
    this.bind(); this.resize(); this.render();
  }
  bind() {
    this.canvas.addEventListener('pointerdown', (event) => { this.dragging = true; this.canvas.setPointerCapture(event.pointerId); this.x = event.clientX; this.y = event.clientY; });
    this.canvas.addEventListener('pointermove', (event) => { if (!this.dragging) return; this.lon -= (event.clientX - this.x) * .12; this.lat += (event.clientY - this.y) * .12; this.x = event.clientX; this.y = event.clientY; this.render(); });
    this.canvas.addEventListener('pointerup', () => { this.dragging = false; });
    this.canvas.addEventListener('wheel', (event) => { event.preventDefault(); this.fov = Math.max(35, Math.min(95, this.fov + event.deltaY * .035)); this.camera.fov = this.fov; this.camera.updateProjectionMatrix(); this.render(); }, { passive: false });
    window.addEventListener('resize', () => this.resize());
  }
  resize() { const { clientWidth: width, clientHeight: height } = this.canvas; this.renderer.setSize(width, height, false); this.camera.aspect = width / height; this.camera.updateProjectionMatrix(); this.render(); }
  reset() { this.lon = 0; this.lat = 0; this.fov = 72; this.camera.fov = 72; this.camera.updateProjectionMatrix(); this.render(); }
  render() { this.lat = Math.max(-85, Math.min(85, this.lat)); const phi = THREE.MathUtils.degToRad(90 - this.lat); const theta = THREE.MathUtils.degToRad(this.lon); this.camera.lookAt(500 * Math.sin(phi) * Math.cos(theta), 500 * Math.cos(phi), 500 * Math.sin(phi) * Math.sin(theta)); this.renderer.render(this.scene, this.camera); }
  load(url) { $('#viewer-loading').hidden = false; new THREE.TextureLoader().load(url, (texture) => { texture.colorSpace = THREE.SRGBColorSpace; texture.minFilter = THREE.LinearFilter; if (this.material.map) this.material.map.dispose(); this.material.map = texture; this.material.color.set(0xffffff); this.material.needsUpdate = true; this.reset(); $('#viewer-loading').hidden = true; }, undefined, () => { $('#viewer-loading').textContent = 'Unable to load the panorama'; }); }
}

function update(item) {
  $('#status').textContent = item.message;
  $('#percent').textContent = `${item.progress}%`;
  $('#bar').style.width = `${item.progress}%`;
  if (item.id && item.type === 'accepted') activeJobId = item.id;
  if (item.type === 'complete') {
    latestPanoramaUrl = item.image_url;
    activeJobId = undefined; cancel.hidden = true;
    $('#image').src = item.image_url; $('#open').href = item.image_url; $('#open-original').href = item.original_url || item.image_url;
    const quality = item.quality ? ` · quality ${item.quality.score}` : '';
    const seed = item.selected_seed !== undefined ? ` · seed ${item.selected_seed}` : '';
    const timing = item.cached ? ' · cached' : Number.isFinite(item.seconds) ? ` · ${item.seconds}s` : '';
    $('#result-meta').textContent = `${item.width} × ${item.height}${quality}${seed}${timing}`;
    const canBuildWorld = item.quality_gate_passed !== false;
    $('#build-world').disabled = !canBuildWorld;
    $('#build-world').title = canBuildWorld ? '' : 'Panorama must pass the spherical seam and detail gate before 3D reconstruction';
    $('#build-world').textContent = canBuildWorld ? 'Refine into 3D world' : 'Regenerate before 3D build';
    // Keep the archival/refinement output at 8K, but render the native/preview
    // panorama in WebGL. Some integrated browser contexts reject an 8K texture
    // even though the same image opens normally as a flat image.
    const viewerUrl = item.preview_image_url || item.native_image_url || item.image_url;
    viewer.hidden = false; panoramaViewer ||= new PanoramaViewer($('#pano-canvas')); panoramaViewer.load(viewerUrl);
    viewer.scrollIntoView({ behavior: 'smooth', block: 'start' });
    if (item.splat_url) window.dispatchEvent(new CustomEvent('aetheria:splat-ready', { detail: { url: item.splat_url } }));
  }
  if (item.type === 'cancelled') { activeJobId = undefined; cancel.hidden = true; }
  if (item.type === 'error') { cancel.hidden = true; throw new Error(item.message); }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault(); viewer.hidden = true; progress.hidden = false; generate.disabled = true; cancel.hidden = false;
  update({ progress: 0, message: 'Connecting to the GPU' }); controller = new AbortController();
  try {
    const response = await fetch('/api/generate', { method: 'POST', headers: { 'content-type': 'application/json' }, signal: controller.signal, body: JSON.stringify({ prompt: $('#prompt').value, seed: Number($('#seed').value), steps: 40, detail_mode: $('#detail-mode').value }) });
    if (!response.ok) throw new Error(await response.text());
    const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = '';
    while (true) { const { value, done } = await reader.read(); if (done) break; buffer += decoder.decode(value, { stream: true }); const lines = buffer.split('\n'); buffer = lines.pop(); for (const line of lines) if (line.trim()) update(JSON.parse(line)); }
  } catch (error) { if (error.name !== 'AbortError') update({ progress: 100, message: error.message }); }
  finally { generate.disabled = false; }
});

cancel.addEventListener('click', async () => {
  if (activeJobId) fetch(`/api/jobs/${activeJobId}`, { method: 'DELETE' }).catch(() => {});
  controller?.abort(); activeJobId = undefined; update({ progress: 100, message: 'Cancelling generation' });
});
$('#reset-view').addEventListener('click', () => panoramaViewer?.reset());
window.addEventListener('aetheria:panorama-ready', (event) => {
  const url = event.detail?.url;
  if (!url) return;
  latestPanoramaUrl = url;
  $('#image').src = url;
  $('#open').href = url;
  $('#open-original').href = url;
  $('#result-meta').textContent = '2:1 equirectangular source';
  viewer.hidden = false;
  panoramaViewer ||= new PanoramaViewer($('#pano-canvas'));
  panoramaViewer.load(url);
});
$('#build-world').addEventListener('click', async () => {
  if (!latestPanoramaUrl) return;
  $('#world-progress').hidden = false; $('#build-world').disabled = true;
  try {
    const description = $('#prompt').value.trim();
    const outdoorWords = /\b(outdoor|street|city|forest|garden|valley|mountain|beach|desert|village|exterior)\b/i;
    const response = await fetch('/api/worlds/generate', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ panorama_url: latestPanoramaUrl, quality: 'marble', description, scene_type: outdoorWords.test(description) ? 'outdoor' : 'indoor' }) });
    if (!response.ok) throw new Error(await response.text());
    const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = '';
    while (true) {
      const { value, done } = await reader.read(); if (done) break;
      buffer += decoder.decode(value, { stream: true }); const lines = buffer.split('\n'); buffer = lines.pop();
      for (const line of lines) if (line.trim()) {
        const item = JSON.parse(line); $('#world-status').textContent = item.message; $('#world-percent').textContent = `${item.progress}%`; $('#world-bar').style.width = `${item.progress}%`;
        if (item.type === 'error') throw new Error(item.message);
        if (item.type === 'quality_rejected') {
          const score = item.quality?.score;
          throw new Error(`${item.message}${score !== undefined ? ` (world score ${score}/100)` : ''}. Refine the panorama or generate another candidate before rebuilding.`);
        }
        if (item.splat_url) {
          window.dispatchEvent(new CustomEvent('aetheria:splat-ready', { detail: { url: item.splat_url, previewUrl: item.preview_splat_url, manifestUrl: item.manifest_url } }));
          history.replaceState(null, '', `?splat=${encodeURIComponent(item.splat_url)}&manifest=${encodeURIComponent(item.manifest_url)}#splat-viewer`);
          document.querySelector('#splat-viewer')?.scrollIntoView({ behavior: 'smooth' });
        }
      }
    }
  } catch (error) { $('#world-status').textContent = error.message; }
  finally { $('#build-world').disabled = false; }
});
$('#preview-prompt').addEventListener('click', async () => {
  const response = await fetch('/api/direct-prompt', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ prompt: $('#prompt').value }) });
  if (!response.ok) return;
  const plan = await response.json();
  $('#directed-label').textContent = `${plan.scene_type} · ${plan.lighting} · ${plan.materials.length ? plan.materials.join(', ') : 'physically based materials'}`;
  $('#directed-text').textContent = plan.prompt;
  $('#directed-preview').hidden = false;
});

const initialImage = new URLSearchParams(location.search).get('image');
if (initialImage?.startsWith('/outputs/')) {
  const is8K = /(?:8k|8192)/i.test(initialImage);
  update({ type: 'complete', progress: 100, message: 'Panorama loaded', image_url: initialImage, original_url: initialImage, width: is8K ? 8192 : 2048, height: is8K ? 4096 : 1024, cached: true });
}
