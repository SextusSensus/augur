'use client';
import { useEffect, useRef, useState } from 'react';
import { Box, Check, Cloud, Download, Film, Images, LoaderCircle, Orbit, Route, Rotate3d, Sparkles, Upload } from 'lucide-react';
import { Button, buttonVariants } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Progress, ProgressLabel, ProgressValue } from '@/components/ui/progress';
import { CameraDirector, type CameraPathRun } from '@/components/camera-director';

type ViewerCamera = { position: [number, number, number]; look_at: [number, number, number]; up: [number, number, number]; fov: number };
type Job = { job_id: string; source_job_id?: string; state: string; progress: number; message: string; point_count?: number; splat_count?: number; output_format?: string; generator_backend?: string; captured_view_count?: number; generated_view_count?: number; reconstruction_view_count?: number; viewer_camera?: ViewerCamera; artifacts?: { splat?: string; pointcloud?: string; cinematic?: string; glb?: string } };

async function readJson(response: Response) {
  const text = await response.text();
  if (!text) throw new Error(`The server returned an empty response (${response.status}).`);
  try { return JSON.parse(text); } catch { throw new Error(`The server returned an invalid response (${response.status}).`); }
}

function PointCloud({ jobId, onError }: { jobId: string; onError: (message: string) => void }) {
  const host = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!host.current) return;
    let disposed = false; let cleanup = () => {};
    Promise.all([import('three'), import('three/examples/jsm/loaders/PLYLoader.js'), import('three/examples/jsm/controls/OrbitControls.js')]).then(([THREE, { PLYLoader }, { OrbitControls }]) => {
      if (disposed || !host.current) return;
      const el = host.current; const scene = new THREE.Scene(); scene.background = new THREE.Color('#07100f');
      const camera = new THREE.PerspectiveCamera(45, el.clientWidth / el.clientHeight, .01, 10000); camera.position.set(0, 0, 4);
      const renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(el.clientWidth, el.clientHeight); el.appendChild(renderer.domElement);
      const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true;
      fetch(`/api/jobs/${jobId}/scene`).then(r => { if (!r.ok) throw new Error(`Scene unavailable (${r.status})`); return r.arrayBuffer(); }).then(buffer => {
        const geometry = new PLYLoader().parse(buffer); geometry.computeBoundingSphere(); const sphere = geometry.boundingSphere!;
        if (!sphere || !Number.isFinite(sphere.radius)) throw new Error('The scene file contains no displayable points.');
        geometry.translate(-sphere.center.x, -sphere.center.y, -sphere.center.z);
        scene.add(new THREE.Points(geometry, new THREE.PointsMaterial({ size: Math.max(sphere.radius / 500, .002), vertexColors: true, sizeAttenuation: true })));
        camera.position.set(0, 0, Math.max(sphere.radius * 2.2, 1)); controls.update();
      }).catch(reason => onError(reason instanceof Error ? reason.message : 'The scene could not be displayed.'));
      let frame = 0; const draw = () => { controls.update(); renderer.render(scene, camera); frame = requestAnimationFrame(draw); }; draw();
      const resize = () => { camera.aspect = el.clientWidth / el.clientHeight; camera.updateProjectionMatrix(); renderer.setSize(el.clientWidth, el.clientHeight); };
      window.addEventListener('resize', resize); cleanup = () => { cancelAnimationFrame(frame); window.removeEventListener('resize', resize); renderer.dispose(); el.replaceChildren(); };
    });
    return () => { disposed = true; cleanup(); };
  }, [jobId, onError]);
  return <div ref={host} className="h-full min-h-[420px] w-full" aria-label="Interactive point cloud viewer" />;
}

function SplatWorld({ jobId, viewerCamera, onError, onReady, pathRun }: { jobId: string; viewerCamera?: ViewerCamera; onError: (message: string) => void; onReady: (ready: boolean) => void; pathRun: CameraPathRun | null }) {
  const host = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<any>(null);
  const pathFrame = useRef(0);
  useEffect(() => {
    if (!host.current) return;
    onReady(false);
    let disposed = false; let cleanup = () => {};
    import('@mkkellogg/gaussian-splats-3d').then(async GaussianSplats3D => {
      if (disposed || !host.current) return;
      const el = host.current;
      const viewer = new GaussianSplats3D.Viewer({ rootElement: el, cameraUp: viewerCamera?.up ?? [0, -1, 0], initialCameraPosition: viewerCamera?.position ?? [0, 0, 0], initialCameraLookAt: viewerCamera?.look_at ?? [0, 0, 5], sharedMemoryForWorkers: false, gpuAcceleratedSort: false, antialiased: true });
      // Keep the floating-point Gaussian scales/quaternions from training.
      // The legacy .splat format quantizes these values to bytes and visibly
      // softens fine geometry such as chair legs and object boundaries.
      await viewer.addSplatScene(`/api/jobs/${jobId}/splat?format=ply`, { format: GaussianSplats3D.SceneFormat.Ply, splatAlphaRemovalThreshold: 1, showLoadingUI: false });
      if (disposed) { try { viewer.dispose(); } catch { /* viewer may already have detached its canvas */ } return; }
      viewerRef.current = viewer;
      if (viewerCamera?.fov) { viewer.camera.fov = viewerCamera.fov; viewer.camera.updateProjectionMatrix(); }
      viewer.start();
      onReady(true);
      cleanup = () => {
        cancelAnimationFrame(pathFrame.current);
        viewerRef.current = null;
        onReady(false);
        // gaussian-splats-3d owns DOM nodes below `el`. During a React mode
        // switch its dispose path can race the host unmount and try to remove
        // an already-detached canvas. Disposal is best-effort at that point.
        try {
          viewer.stop?.();
          // dispose() is asynchronous in gaussian-splats-3d. React can detach
          // the host before its internal cleanup reaches removeChild(), so
          // absorb that expected teardown race instead of surfacing the dev
          // error overlay when switching between Explore and Cinematic.
          const disposal = viewer.dispose();
          if (disposal && typeof disposal.catch === 'function') void disposal.catch(() => {});
        } catch { /* already detached */ }
      };
    }).catch(reason => { onReady(false); onError(reason instanceof Error ? reason.message : 'The Gaussian world could not be displayed.'); });
    return () => { disposed = true; cleanup(); };
  }, [jobId, onError, onReady, viewerCamera]);
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || !pathRun) return;
    cancelAnimationFrame(pathFrame.current);
    const started = performance.now(); const target = [0, 0, 4];
    const draw = (now: number) => {
      const t = Math.min((now - started) / (pathRun.duration * 1000), 1); const ease = t * t * (3 - 2 * t);
      let position: [number, number, number];
      if (pathRun.preset === 'orbit') { const angle = -0.72 + ease * 1.44; position = [Math.sin(angle) * 6, -.25, 4 - Math.cos(angle) * 6]; }
      else if (pathRun.preset === 'dolly') position = [0, 0, -5 + ease * 4];
      else if (pathRun.preset === 'crane') position = [0, -ease * 2.6, -5 + ease * 2];
      else { const angle = -0.82 + ease * 1.64; position = [Math.sin(angle) * 8, -2 - Math.sin(ease * Math.PI) * 1.4, 4 - Math.cos(angle) * 8]; }
      viewer.camera.position.set(...position); viewer.camera.fov = 2 * Math.atan(18 / pathRun.focalLength) * 180 / Math.PI; viewer.camera.updateProjectionMatrix();
      if (viewer.controls?.target) { viewer.controls.target.set(...target); viewer.controls.update(); } else viewer.camera.lookAt(...target);
      if (t < 1) pathFrame.current = requestAnimationFrame(draw);
    };
    pathFrame.current = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(pathFrame.current);
  }, [pathRun]);
  return <div ref={host} className="h-full min-h-[620px] w-full" aria-label="Interactive Gaussian splat viewer" />;
}

export default function Home() {
  const [files, setFiles] = useState<File[]>([]); const [job, setJob] = useState<Job | null>(null); const [error, setError] = useState('');
  const [viewMode, setViewMode] = useState<'explore' | 'cinematic'>('explore');
  const [directorOpen, setDirectorOpen] = useState(false); const [pathRun, setPathRun] = useState<CameraPathRun | null>(null);
  const [splatReady, setSplatReady] = useState(false);
  const running = !!job && !['complete', 'error'].includes(job.state);
  useEffect(() => {
    const jobId = new URLSearchParams(window.location.search).get('job');
    if (!jobId) return;
    fetch(`/api/jobs/${jobId}`, { cache: 'no-store' })
      .then(async response => ({ response, result: await readJson(response) }))
      .then(({ response, result }) => {
        if (!response.ok) throw new Error(result.detail || 'Could not load the test result.');
        setJob(result);
      })
      .catch(reason => setError(reason instanceof Error ? reason.message : 'Could not load the test result.'));
  }, []);
  useEffect(() => { if (!running || !job?.job_id) return; const timer = setInterval(async () => { try { const response = await fetch(`/api/jobs/${job.job_id}`, { cache: 'no-store' }); const next = await readJson(response); if (!response.ok) throw new Error(next.detail || 'Could not read job status.'); setJob(next); } catch (reason) { const message = reason instanceof Error ? reason.message : 'Could not read job status.'; setError(message); setJob(current => current ? { ...current, state: 'error', progress: 100, message } : current); } }, 4000); return () => clearInterval(timer); }, [job?.job_id, running]);
  useEffect(() => { if (job?.state === 'complete' && job.artifacts?.cinematic) setViewMode('cinematic'); }, [job?.state, job?.artifacts?.cinematic]);
  async function reconstruct() { if (!files.length) return; setError(''); setJob({ job_id: '', state: 'uploading', progress: 2, message: 'Uploading source views' }); try { const body = new FormData(); files.forEach(file => body.append('files', file)); const response = await fetch('/api/reconstruct', { method: 'POST', body }); const result = await readJson(response); if (!response.ok) throw new Error(result.detail || 'Reconstruction could not start.'); setJob({ ...result, progress: 5, message: 'Provisioning spatial worker' }); } catch (reason) { setError(reason instanceof Error ? reason.message : 'Reconstruction could not start.'); setJob(null); } }
  async function generateWorld(run: CameraPathRun) { if (!job?.job_id) return; setError(''); try { const response = await fetch(`/api/jobs/${job.job_id}/cinematics`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ preset: run.preset, duration: run.duration, focal_length: run.focalLength, seed: 123, fidelity: .75, resolution: 'standard' }) }); const result = await readJson(response); if (!response.ok) throw new Error(result.detail || 'Generative cinematic could not start.'); setDirectorOpen(false); setViewMode('cinematic'); setJob({ ...result, progress: 1, message: 'Provisioning camera-conditioned world worker' }); window.history.replaceState(null, '', `?job=${result.job_id}`); } catch (reason) { setError(reason instanceof Error ? reason.message : 'Generative cinematic could not start.'); } }
  return <main className="min-h-screen bg-background text-foreground">
    <header className="flex h-16 items-center justify-between border-b border-white/10 px-5 md:px-8"><div className="flex items-center gap-3"><div className="grid size-9 place-items-center rounded-xl bg-primary text-primary-foreground"><Box className="size-5" /></div><div><p className="font-semibold tracking-tight">Spatial Forge</p><p className="text-[11px] uppercase tracking-[.16em] text-muted-foreground">Generative worlds</p></div></div><div className="flex items-center gap-2"><Badge variant="outline"><Cloud /> Managed inference</Badge><Badge className="bg-emerald-400 text-emerald-950"><span className="size-1.5 rounded-full bg-emerald-950" /> Spatial + Cinematic</Badge></div></header>
    <section className="grid min-h-[calc(100vh-4rem)] lg:grid-cols-[390px_1fr]">
      <aside className="border-r border-white/10 p-5 md:p-7"><p className="text-xs font-medium uppercase tracking-[.18em] text-primary">New reconstruction</p><h1 className="mt-3 text-3xl font-semibold tracking-[-.04em]">Turn views into navigable space.</h1><p className="mt-3 text-sm leading-6 text-muted-foreground">Upload overlapping photos of one scene. We recover camera poses, depth, a native Gaussian world, and a cinematic camera pass.</p>
        <label className="mt-7 flex min-h-48 cursor-pointer flex-col items-center justify-center rounded-2xl border border-dashed border-primary/40 bg-primary/[.05] p-6 text-center transition hover:bg-primary/[.09]"><input className="sr-only" type="file" accept="image/*" multiple onChange={e => setFiles(Array.from(e.target.files || []))} /><div className="grid size-11 place-items-center rounded-xl bg-primary/15 text-primary"><Upload /></div><span className="mt-4 text-sm font-medium">Choose scene images</span><span className="mt-1 text-xs text-muted-foreground">1–30 JPG, PNG, or WebP views · 8+ overlapping views recommended</span></label>
        {files.length > 0 && <div className="mt-4 rounded-xl border border-white/10 bg-card p-3"><div className="flex items-center gap-2 text-sm"><Images className="size-4 text-primary" /><span>{files.length} views ready</span><Check className="ml-auto size-4 text-emerald-400" /></div><p className="mt-2 truncate text-xs text-muted-foreground">{files.map(f => f.name).join(' · ')}</p></div>}
        <Button size="lg" className="mt-4 h-11 w-full" disabled={!files.length || running} onClick={reconstruct}>{running ? <LoaderCircle className="animate-spin" /> : <Sparkles />} Reconstruct scene</Button>
        {job && <div className="mt-6 rounded-xl border border-white/10 bg-card p-4"><Progress value={job.progress}><ProgressLabel className="capitalize">{job.state}</ProgressLabel><ProgressValue>{job.progress}%</ProgressValue></Progress><p className="mt-3 text-xs text-muted-foreground">{job.message}</p>{(job.splat_count || job.point_count) && <p className="mt-2 font-mono text-xs text-primary">{(job.splat_count || job.point_count)!.toLocaleString()} {job.splat_count ? 'optimized splats' : 'points'}</p>}{job.generated_view_count ? <div className="mt-3 flex gap-2"><Badge variant="outline">{job.captured_view_count} captured</Badge><Badge variant="outline">{job.generated_view_count} generated</Badge></div> : null}</div>}{error && <p className="mt-4 rounded-xl border border-red-400/20 bg-red-400/10 p-3 text-sm text-red-300">{error}</p>}
        <div className="mt-8 border-t border-white/10 pt-5"><p className="text-xs font-medium text-muted-foreground">CAPABILITY TODAY</p><ul className="mt-3 space-y-2 text-xs text-muted-foreground"><li>✓ Multi-view geometry and camera recovery</li><li>✓ Native 3D Gaussian splat reconstruction</li><li>✓ Exact camera-path direction</li>{job?.generated_view_count ? <><li>✓ Camera-conditioned unseen-view generation</li><li>✓ Generative cinematic and rebuilt world</li></> : <li className="opacity-55">○ Generate unseen space after reconstruction</li>}</ul></div>
      </aside>
      <div className="relative min-h-[620px] overflow-hidden bg-[#07100f]">
        {job?.state === 'complete' && job.job_id ? (viewMode === 'cinematic' && job.artifacts?.cinematic ? <video className="h-full min-h-[620px] w-full bg-black object-contain" src={`/api/jobs/${job.job_id}/cinematic`} controls autoPlay loop playsInline /> : job.artifacts?.splat ? <SplatWorld jobId={job.job_id} viewerCamera={job.viewer_camera} onError={setError} onReady={setSplatReady} pathRun={pathRun} /> : <PointCloud jobId={job.job_id} onError={setError} />) : <div className="absolute inset-0 grid place-items-center p-8"><div className="max-w-md text-center"><div className="mx-auto grid size-20 place-items-center rounded-full border border-primary/20 bg-primary/5 text-primary"><Rotate3d className="size-9" /></div><h2 className="mt-5 text-xl font-medium text-white">Your scene will appear here</h2><p className="mt-2 text-sm leading-6 text-white/50">Drag to orbit, scroll to zoom, and inspect the reconstructed space when processing completes.</p></div></div>}
        {job?.state === 'complete' && viewMode === 'explore' && job.artifacts?.splat && !splatReady && <div className="pointer-events-none absolute inset-0 grid place-items-center"><div className="flex items-center gap-2 rounded-full border border-white/10 bg-black/60 px-4 py-2 text-xs text-white/70 backdrop-blur"><LoaderCircle className="size-4 animate-spin text-primary" /> Loading Gaussian world</div></div>}
        {job?.state === 'complete' && job.artifacts?.splat && <div className="absolute left-1/2 top-5 z-20 flex -translate-x-1/2 gap-1 rounded-xl border border-white/10 bg-black/60 p-1 backdrop-blur"><Button size="sm" variant={viewMode === 'explore' && !directorOpen ? 'default' : 'ghost'} onClick={() => { setViewMode('explore'); setDirectorOpen(false); }}><Orbit /> Explore</Button>{job.artifacts.cinematic && <Button size="sm" variant={viewMode === 'cinematic' ? 'default' : 'ghost'} onClick={() => { setViewMode('cinematic'); setDirectorOpen(false); }}><Film /> Cinematic</Button>}<Button size="sm" variant={directorOpen ? 'default' : 'ghost'} onClick={() => { setViewMode('explore'); setDirectorOpen(open => !open); }}><Route /> Direct</Button><a className={buttonVariants({ variant: 'ghost', size: 'sm' })} href={`/api/jobs/${job.job_id}/splat`} download><Download /> Splat</a></div>}
        {job?.state === 'complete' && directorOpen && <CameraDirector ready={splatReady} onPreview={run => { setViewMode('explore'); setPathRun(run); }} onGenerate={generateWorld} />}
        {viewMode === 'explore' && <div className="pointer-events-none absolute bottom-5 left-5 flex gap-2"><Badge className="bg-black/50 text-white backdrop-blur" variant="outline">Orbit · drag</Badge><Badge className="bg-black/50 text-white backdrop-blur" variant="outline">Zoom · scroll</Badge></div>}
      </div>
    </section>
  </main>;
}
