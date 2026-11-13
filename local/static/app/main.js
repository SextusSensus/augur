// Augur dashboard: the shell. The navigation is the pipeline itself (Capture, Ground, Fuse, Twin, Refine),
// then the two utility pages (Runs, Generate). Routes are hashes: #/worlds, #/worlds/<id>, #/runs/<id>.
import { auth, locked, onAuth, setKey } from "./api.js";
import * as live from "./live.js";
import { $, h, swap } from "./ui.js";
import * as viewer from "./viewer-dialog.js";
import { overview } from "./pages/overview.js";
import { recordings } from "./pages/recordings.js";
import { worlds, world } from "./pages/worlds.js";
import { fusion } from "./pages/fusion.js";
import { workers, workerTwin } from "./pages/workers.js";
import { twin } from "./pages/twin.js";
import { datasets } from "./pages/datasets.js";
import { runs, run } from "./pages/runs.js";
import { generate } from "./pages/generate.js";

const STAGES = [
  { path: "recordings", step: "Capture", name: "Recordings", page: recordings },
  { path: "workers", step: "Wearer", name: "Workers", page: workers, detail: workerTwin },
  { path: "worlds", step: "Ground", name: "Worlds", page: worlds, detail: world },
  { path: "fusion", step: "Fuse", name: "Fusion", page: fusion },
  { path: "twin", step: "Twin", name: "Robots", page: twin },
  { path: "datasets", step: "Refine", name: "Datasets", page: datasets },
];
const AUX = [
  { path: "runs", name: "Runs", page: runs, detail: run },
  { path: "generate", name: "Generate", page: generate },
];
const ROUTES = Object.fromEntries([...STAGES, ...AUX].map((r) => [r.path, r]));
// Links from the old dashboard keep working: #tab=jobs&job=<id>, #job=<id>.
function legacy() {
  const params = new URLSearchParams(location.hash.slice(1));
  const job = params.get("job"), tab = params.get("tab");
  if (job && /^[0-9a-f]{32}$/.test(job)) return `#/runs/${job}`;
  return { worlds: "#/worlds", jobs: "#/runs", objects: "#/generate", panoramas: "#/generate" }[tab] || null;
}

function route() {
  if (!location.hash.startsWith("#/")) { const to = legacy(); if (to) history.replaceState(null, "", to); }
  const [path = "", id = ""] = location.hash.replace(/^#\/?/, "").split("/");
  return { path, id: /^[0-9a-f]{32}$/.test(id) ? id : "" };
}

let current = null, currentKey = "";
function navigate() {
  const { path, id } = route();
  const key = `${path}/${id}`;
  if (key === currentKey) return;
  currentKey = key;
  current?.dispose?.();
  const page = $("page");
  page.replaceChildren();
  const entry = ROUTES[path];
  const build = !entry ? overview : id && entry.detail ? entry.detail : entry.page;
  current = build(page, id) || {};
  current.update?.(live.store);
  paintRail();
  window.scrollTo(0, 0);
  page.querySelector("h1")?.focus({ preventScroll: true });
  document.title = `${entry ? entry.name : "Overview"} · Augur`;
}

function counts() {
  const jobs = live.store.jobs || [], caps = live.store.captures;
  return {
    recordings: caps ? caps.length : "",
    worlds: live.store.jobs ? jobs.filter((j) => j.kind === "spatial" && j.state === "complete").length : "",
    runs: live.store.jobs ? jobs.filter((j) => !live.TERMINAL.has(j.state)).length || "" : "",
  };
}

function paintRail() {
  const { path } = route(), n = counts();
  const link = (r, inner) => h("a", { href: `#/${r.path}`, "aria-current": r.path === path ? "page" : null }, inner);
  swap($("stages"), JSON.stringify([path, n]), () => STAGES.map((r) => h("li", {}, link(r, [
    h("span", { class: "node" }), h("span", { class: "label" }, h("span", { class: "step" }, r.step), h("span", { class: "name" }, r.name)),
    h("span", { class: "count" }, String(n[r.path] ?? ""))]))));
  swap($("aux"), JSON.stringify([path, n.runs]), () => AUX.map((r) => h("li", {}, link(r, [
    h("span", { class: "glyph" }), h("span", { class: "name" }, r.name), h("span", { class: "count" }, String(n[r.path] ?? ""))]))));
}

function paintMachine() {
  const { health, healthError, jobs } = live.store;
  const box = $("machine");
  if (healthError) return swap(box, `e${healthError}`, () => [h("span", { class: "machine-head" }, h("span", { class: "pulse bad" }), "Server"), h("span", { class: "machine-what" }, healthError)]);
  if (!health) return swap(box, "wait", () => h("span", { class: "machine-head" }, h("span", { class: "pulse" }), "Checking the server…"));
  const gpu = health.gpus?.[0];
  const running = (jobs || []).find((j) => j.state === "running") || null;
  const waiting = health.queue_length + (health.preparing || 0);
  const what = running ? `${live.kindName(running.kind)}: ${live.titleOf(running)}` : health.running ? `Running a ${live.kindName(health.running.kind).toLowerCase()}` : "Idle";
  const detail = running ? `${live.progressOf(running)}% · ${live.messageOf(running)}` : "";
  const key = JSON.stringify([gpu?.name, what, detail, waiting]);
  swap(box, key, () => [
    h("span", { class: "machine-head" }, h("span", { class: `pulse ${running || health.running ? "on" : "ok"}` }),
      gpu ? `${gpu.name.replace(/^NVIDIA GeForce /, "")} · ${gpu.memory_total}` : "No GPU visible"),
    h("span", { class: "machine-what" }, what),
    detail && h("span", { class: "machine-detail" }, detail),
    running && Object.assign(h("progress", { max: 100, "aria-label": "Progress of the running job" }), { value: live.progressOf(running) }),
    h("span", { class: "hint", style: "margin:0" }, waiting ? `${waiting} waiting in line` : "Nothing waiting")]);
  box.href = running ? `#/runs/${running.job_id}` : "#/runs";
}

function paintAccess() {
  const button = $("access");
  button.hidden = auth.required !== true;
  button.textContent = auth.rejected ? "Access key rejected: enter it again" : auth.key ? "Change access key" : "Enter access key";
  button.classList.toggle("bad", auth.rejected);
  if (locked() && auth.required === true && !$("key-dialog").open && !askedOnce) { askedOnce = true; $("key-dialog").showModal(); }
}
let askedOnce = false;

$("access").addEventListener("click", () => $("key-dialog").showModal());
$("key-cancel").addEventListener("click", () => $("key-dialog").close());
$("key-form").addEventListener("submit", () => { setKey($("key").value); $("key").value = ""; });

viewer.wire();
live.on((store) => { paintRail(); paintMachine(); current?.update?.(store); });
onAuth(paintAccess);
window.addEventListener("hashchange", navigate);
navigate();
live.start();
