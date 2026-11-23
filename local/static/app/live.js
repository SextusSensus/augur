// Live state of the server: health and jobs every 2.5 s while the tab is visible, recordings every 20 s
// (and right after an upload or a new job). Pages subscribe and repaint only what changed.
import { api, getJSON, locked, onAuth, setRequired } from "./api.js";

export const TERMINAL = new Set(["complete", "error", "cancelled"]);
export const store = { health: null, healthError: "", jobs: null, jobsError: "", captures: null, capturesError: "", updated: 0 };
const listeners = new Set();
export const on = (fn) => { listeners.add(fn); return () => listeners.delete(fn); };
const emit = () => listeners.forEach((fn) => fn(store));

let token = 0, inFlight = null;
// One refresh at a time: GET /jobs can take longer than the 2.5 s poll on a busy box, and dropping every
// slow answer for a newer one meant the list never arrived.
export function refresh() {
  inFlight ??= load().finally(() => { inFlight = null; });
  return inFlight;
}
async function load() {
  const mine = ++token;
  try {
    const health = await (await fetch("/health")).json();
    setRequired(health.auth !== false);
    store.health = health;
    store.healthError = "";
  } catch { store.healthError = "The Augur server isn't answering. Is the augur container running?"; }
  if (!locked()) {
    try {
      const data = await getJSON("/jobs");
      if (mine !== token) return;
      store.jobs = data.jobs.filter((job) => job.state !== "cancelled");  // cancelled jobs made nothing; their files stay on disk
      store.jobsError = "";
    } catch (error) { if (mine === token) store.jobsError = error.message; }
  }
  if (mine === token) { store.updated = Date.now(); emit(); }
}

export async function refreshCaptures() {
  if (locked()) return emit();
  try { store.captures = (await getJSON("/captures")).captures; store.capturesError = ""; }
  catch (error) { store.capturesError = error.message; }
  emit();
}

export function start() {
  onAuth(() => { store.jobs = store.captures = null; refresh().then(refreshCaptures); });
  refresh().then(refreshCaptures);
  setInterval(() => document.visibilityState === "visible" && refresh(), 2500);
  setInterval(() => document.visibilityState === "visible" && refreshCaptures(), 20000);
  document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && refresh());
}

// ---- derived views --------------------------------------------------------------------------------
export const job = (id) => (store.jobs || []).find((item) => item.job_id === id) || null;
export const capture = (id) => (store.captures || []).find((item) => item.capture_id === id) || null;
export const progressOf = (item) => Number(item.status?.progress ?? (item.state === "complete" ? 100 : 0)) || 0;
export const messageOf = (item) => item.state === "queued" ? `Waiting in line, position ${item.queue_position + 1}` : (item.status?.message || "");
export const REAL_WORLD = new Set(["spatial"]);
export const GENERATED_WORLD = new Set(["worldgen", "framecrafter", "viewcrafter"]);
export const deviceOf = (summary) => !summary ? null : summary.source === "mentra-live" ? "Mentra" : summary.has_poses || summary.has_depth ? "iPhone" : "Video";

/** A recording's readable name: a UUID-named run (the iPhone app's default) becomes "iPhone run, <when>". */
export function recordingName(item) {
  if (!item) return "";
  const raw = String(item.name || "").replace(/\.zip$/i, "");
  if (!/^[0-9A-Fa-f]{8}-[0-9A-Fa-f-]{27}$/.test(raw) && !/^mentra-glasses-\d{8}-\d{6}$/.test(raw)) return raw;
  const t = item.summary?.started_at || item.uploaded_at;
  const stamp = t ? new Date(t * 1000).toLocaleString([], { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : raw.slice(0, 8);
  return `${deviceOf(item.summary) || "Recorded"} run, ${stamp}`;
}

/** The recording a job was made from (captures list each job they started). */
export function captureOf(jobId) {
  for (const item of store.captures || []) if ((item.jobs || []).includes(jobId)) return item;
  return null;
}
export const isSyntheticCapture = (item) => Boolean(item?.summary?.synthetic);

/** Clean jobs (kind "clean") still queued or running, by the world they clean. */
export function activeCleans() {
  const map = new Map();
  for (const item of store.jobs || []) {
    if (item.kind !== "clean" || TERMINAL.has(item.state)) continue;
    const source = item.status?.source_job_id || cleanSources.get(item.job_id);
    if (source) map.set(source, item);
    else if (!cleanSources.has(item.job_id)) {  // queued: no status yet, read its request once
      cleanSources.set(item.job_id, null);
      api(`/files/clean-jobs/${item.job_id}/request.json`).then((r) => r.json())
        .then((request) => { cleanSources.set(item.job_id, request.source_job_id); emit(); }).catch(() => {});
    }
  }
  return map;
}
const cleanSources = new Map();

/** The world cleaner's result for a world: clean/clean_status.json, fetched once (again while "cleaning"). */
const cleanStates = new Map();
export function cleanState(jobId) {
  const known = cleanStates.get(jobId);
  if (known === undefined || (known && known.state === "cleaning" && Date.now() - known.at > 20000)) {
    cleanStates.set(jobId, known ? { ...known, at: Date.now() } : null);
    api(`/files/spatial-jobs/${jobId}/clean/clean_status.json`).then((r) => r.json())
      .then((value) => { cleanStates.set(jobId, { ...value, at: Date.now() }); emit(); })
      .catch(() => { cleanStates.set(jobId, { state: "none", at: Date.now() }); emit(); });
  }
  return cleanStates.get(jobId) || null;
}
export const forgetClean = (jobId) => cleanStates.delete(jobId);

/** A job's request.json (never changes): prompts for objects and panoramas, source for cinematics. */
const requests = new Map();
const REQUEST_PATHS = { object: "model-jobs/{id}/request.json", panorama: "jobs/{id}/request.json", worldgen: "jobs/{id}/world-request.json",
  framecrafter: "spatial-jobs/{id}/request.json", viewcrafter: "spatial-jobs/{id}/request.json", clean: "clean-jobs/{id}/request.json", export: "export-jobs/{id}/request.json", align: "align-jobs/{id}/request.json",
  worker_twin: "worker-twins/{id}/request.json", twin_train: "twin-train/{id}/request.json", twin_objects: "twin-objects/{id}/request.json" };
export function requestOf(item) {
  const path = REQUEST_PATHS[item.kind];
  if (path && !requests.has(item.job_id)) {
    requests.set(item.job_id, null);
    api(`/files/${path.replace("{id}", item.job_id)}`).then((r) => r.json())
      .then((value) => { requests.set(item.job_id, value); emit(); }).catch(() => {});
  }
  return requests.get(item.job_id) || {};
}

const KIND_NAMES = { spatial: "3D world", framecrafter: "Cinematic world", viewcrafter: "Cinematic world", worldgen: "World from a panorama",
  panorama: "Panorama", object: "3D object", clean: "World clean-up", export: "Dataset episode", align: "Glasses alignment",
  worker_twin: "Worker twin", twin_train: "Robot training", twin_objects: "3D objects" };
export const kindName = (kind) => KIND_NAMES[kind] || kind;

/** A readable title for any job. */
// Jobs run on rented hardware (status.compute, written when results are brought back): a tag such as "Rented H200".
export const rentedTag = (job) => job?.status?.compute?.rented ? `Rented ${job.status.compute.gpu || "GPU"}` : null;

export function titleOf(item) {
  if (!item) return "";
  const request = requestOf(item);
  const prompt = typeof request.prompt === "string" && request.prompt.trim();
  if (item.kind === "object") return prompt || (request.inputs?.length ? `Object from ${request.inputs.length > 1 ? `${request.inputs.length} photos` : request.inputs[0]}` : "3D object");
  if (item.kind === "panorama") return prompt || "Panorama";
  if (item.kind === "clean") return `Clean-up of world ${String(request.source_job_id || item.status?.source_job_id || "").slice(0, 8)}`;
  if (item.kind === "export") return `Episode for dataset ${request.dataset || item.status?.dataset || ""}`;
  if (item.kind === "align") return "Glasses run placed in a world";
  if (item.kind === "worker_twin") {
    const source = capture(request.capture_id || item.status?.capture_id);
    return source ? `Worker twin: ${recordingName(source)}` : "Worker twin";
  }
  if (item.kind === "spatial") {
    const source = captureOf(item.job_id);
    return source ? recordingName(source) : "3D world from photos";
  }
  return KIND_NAMES[item.kind] || item.kind;
}
