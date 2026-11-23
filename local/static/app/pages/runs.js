// Runs: everything the machine has done or is doing (the job queue), and one run's page: progress, the
// worker's own words, files, log, cancel.
import { api, download, getJSON, locked } from "../api.js";
import * as live from "../live.js";
import { ago, bytes, chip, empty, failure, h, header, paint, short, skeleton, status, swap, when } from "../ui.js";
import * as viewer from "../viewer-dialog.js";

const PREVIEWABLE = /\.(png|jpe?g|webp|gif|mp4|webm|json|log|txt)$/i;
const tone = (state) => ({ complete: "ok", running: "run", error: "bad", cancelled: "off", cancelling: "off" }[state] || "wait");
const FILTERS = [["all", "All"], ["active", "Running and waiting"], ["error", "Failed"], ["complete", "Finished"]];

export function runs(root) {
  let filter = "all";
  const list = h("div", { class: "list" }), stamp = h("span", { class: "hint", style: "margin:0" });
  const filters = h("div", { class: "filters", role: "group", "aria-label": "Show" }, FILTERS.map(([id, label]) =>
    h("button", { type: "button", "aria-pressed": String(id === filter), onclick: (event) => {
      filter = id;
      for (const b of filters.children) b.setAttribute("aria-pressed", String(b === event.currentTarget));
      update(live.store);
    } }, label)));
  root.append(header("Runs", "One job at a time on the GPU; the rest wait in line. A run that stops making progress is ended with the reason."),
    h("div", { class: "row spread" }, filters, stamp), list);
  function update(store) {
    if (locked()) return paint(list, [["locked", () => empty("Enter the access key (bottom left) to see runs.")]]);
    if (store.jobsError && !store.jobs) return paint(list, [["err", () => failure(`Couldn't load runs: ${store.jobsError}`, live.refresh)]]);
    if (!store.jobs) return paint(list, [["load", () => skeleton(5)]]);
    stamp.textContent = store.jobsError ? `Update failed: ${store.jobsError}` : `Updated ${new Date(store.updated).toLocaleTimeString()}`;
    const items = store.jobs.filter((j) => filter === "all" || (filter === "active" ? !live.TERMINAL.has(j.state) : j.state === filter));
    if (!items.length) return paint(list, [[`empty-${filter}`, () => empty(filter === "all" ? "Nothing has run yet. Upload a recording to start." : "Nothing here.")]]);
    paint(list, items.map((j) => [JSON.stringify([j.job_id, j.state, live.progressOf(j), live.messageOf(j), live.titleOf(j)]), () =>
      h("a", { class: "item plain", href: `#/runs/${j.job_id}` },
        h("span", { class: "item-main" },
          h("span", { class: "item-title" }, live.titleOf(j), chip(j.state, tone(j.state)), live.rentedTag(j) && chip(live.rentedTag(j), "run")),
          h("span", { class: "item-meta" }, h("span", {}, live.kindName(j.kind)), h("span", { class: "mono" }, short(j.job_id)), h("span", { title: when(j.submitted_at) }, ago(j.submitted_at)),
            live.messageOf(j) && h("span", {}, live.messageOf(j)))),
        h("span", { class: "item-side" }, live.TERMINAL.has(j.state) || j.state === "preparing" ? null
          : Object.assign(h("progress", { max: 100, "aria-label": `${live.progressOf(j)}%` }), { value: live.progressOf(j) })))]));
  }
  return { update };
}

export function run(root, id) {
  let job = null, error = "", fetched = 0, disposed = false, previewUrl = null;
  const head = h("div"), facts = h("dl", { class: "kv" }), meter = h("progress", { max: 100, "aria-label": "Progress" }), message = h("p", { class: "note", style: "font-size:15px;color:var(--text)" });
  const actions = h("div", { class: "row", style: "margin:14px 0" }), note = status();
  const filesBox = h("div"), preview = h("div", { class: "preview", "aria-live": "polite" });
  const logText = h("pre", {}, "Open to load the log."), log = h("details", { class: "more" }, h("summary", {}, "Worker log (last 300 lines)"), logText);
  log.addEventListener("toggle", () => log.open && load());
  root.append(h("a", { class: "back", href: "#/runs" }, "← All runs"), head,
    h("div", { class: "cols" }, h("div", {}, meter, message, actions, note, h("section", { class: "block", style: "margin-top:20px" }, h("h2", {}, "Files"), filesBox, preview), log),
      h("section", { class: "panel" }, h("h2", {}, "About this run"), facts)));

  async function load() {
    fetched = Date.now();
    try { job = await getJSON(`/jobs/${id}`); error = ""; } catch (e) { error = e.message; }
    if (disposed) return;
    if (log.open && job) {
      const file = (job.artifacts || []).find((a) => a.name.endsWith("/worker.log"));
      if (!file) logText.textContent = "No log yet.";
      else try { logText.textContent = (await (await api(file.url)).text()).split("\n").slice(-300).join("\n") || "(empty)"; }
      catch (e) { logText.textContent = `Couldn't load the log: ${e.message}`; }
    }
    update(live.store);
  }

  async function show(item) {
    const name = item.name.split("/").pop();
    preview.replaceChildren(h("p", { class: "muted" }, `Loading ${name}…`));
    try {
      const blob = await (await api(item.url)).blob();
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      previewUrl = null;
      if (/\.(json|log|txt)$/i.test(name)) return preview.replaceChildren(h("h2", { class: "sub" }, name), h("pre", {}, await blob.text()));
      const type = /\.(mp4|webm)$/i.test(name) ? `video/${name.split(".").pop().toLowerCase()}` : blob.type.startsWith("image/") && blob.type !== "image/svg+xml" ? blob.type : null;
      if (!type) return preview.replaceChildren(h("p", { class: "muted" }, "This file can't be shown here. Download it instead."));
      previewUrl = URL.createObjectURL(new Blob([blob], { type }));
      preview.replaceChildren(h("h2", { class: "sub" }, name), type.startsWith("video/") ? h("video", { src: previewUrl, controls: true, playsInline: true }) : h("img", { src: previewUrl, alt: name }));
    } catch (e) { preview.replaceChildren(h("p", { class: "bad" }, `Couldn't load ${name}: ${e.message}`)); }
  }

  async function cancel() {
    if (!confirm("Cancel this run? A running job is stopped and what it has written so far is kept.")) return;
    try { await api(`/jobs/${id}/cancel`, { method: "POST" }); note.textContent = "Cancelling…"; } catch (e) { note.textContent = `Couldn't cancel: ${e.message}`; }
    live.refresh(); load();
  }

  function update() {
    if (locked()) return swap(head, "locked", () => empty("Enter the access key (bottom left) to see this run."));
    const listed = live.job(id);
    const active = !job || !live.TERMINAL.has(job.state);
    if (Date.now() - fetched > (active ? 2400 : 30000) || (listed && job && listed.state !== job.state)) load();
    if (error && !job) return swap(head, `e${error}`, () => failure(`Couldn't load this run: ${error}`, load));
    if (!job) return swap(head, "load", () => skeleton(3));
    swap(head, JSON.stringify([live.titleOf(job), job.state]), () => header(live.titleOf(job), `${live.kindName(job.kind)}, started ${ago(job.submitted_at)}`));
    meter.hidden = live.TERMINAL.has(job.state);
    meter.value = live.progressOf(job);
    message.textContent = live.messageOf(job) || (job.state === "complete" ? "Finished." : "");
    message.classList.toggle("bad", job.state === "error");
    const source = job.status?.source_job_id, views = job.state === "complete" ? viewer.viewsOf(job) : [];
    swap(actions, JSON.stringify([job.state, job.kind, views.length, source]), () => [
      views.length ? h("button", { type: "button", class: "primary", onclick: () => viewer.open(job) }, job.kind === "panorama" ? "View" : "Open in 3D") : null,
      job.kind === "spatial" && job.state === "complete" ? h("a", { class: "button", href: `#/worlds/${id}` }, "World page") : null,
      job.kind === "clean" && source ? h("a", { class: "button", href: `#/worlds/${source}` }, "The world it cleans") : null,
      live.TERMINAL.has(job.state) ? null : h("button", { type: "button", class: "danger", onclick: cancel }, "Cancel run")]);
    const cap = live.captureOf(id);
    swap(facts, JSON.stringify([job.state, cap?.name, job.queue_position]), () => [
      h("dt", {}, "State"), h("dd", {}, chip(job.state, tone(job.state)), live.rentedTag(job) && chip(live.rentedTag(job), "run")),
      h("dt", {}, "Kind"), h("dd", {}, live.kindName(job.kind)),
      h("dt", {}, "Started"), h("dd", {}, when(job.submitted_at)),
      cap && h("dt", {}, "Recording"), cap && h("dd", {}, `${cap.name} (${live.deviceOf(cap.summary)})`),
      job.queue_position != null && h("dt", {}, "Place in line"), job.queue_position != null && h("dd", {}, String(job.queue_position + 1)),
      h("dt", {}, "ID"), h("dd", { class: "mono", style: "font-size:12px" }, id)]);
    const files = (job.artifacts || []).filter((a) => !/\/robot_sim\/cache\//.test(a.name));
    swap(filesBox, JSON.stringify(files.map((a) => [a.name, a.bytes])), () => files.length ? h("div", { class: "table-wrap" }, h("table", {}, h("tbody", {}, files.map((item) => h("tr", {},
      h("td", { class: "mono", style: "font-size:13px;overflow-wrap:anywhere" }, item.name.split("/").slice(2).join("/") || item.name),
      h("td", { class: "num muted" }, bytes(item.bytes)),
      h("td", {}, h("div", { class: "row", style: "justify-content:flex-end;flex-wrap:nowrap" },
        PREVIEWABLE.test(item.name) ? h("button", { type: "button", class: "quiet", onclick: () => show(item) }, "Show") : null,
        h("button", { type: "button", class: "quiet", onclick: () => download(item, (t) => { note.textContent = t; }) }, "Download")))))))) : empty("No files yet."));
  }
  return { update, dispose: () => { disposed = true; if (previewUrl) URL.revokeObjectURL(previewUrl); } };
}
