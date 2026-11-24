// Ground: the measured 3D worlds (spatial jobs from real recordings). A world's page is where you view it,
// clean it, download it and see the robot runs made in it.
import { download, getJSON, locked, postJob } from "../api.js";
import * as live from "../live.js";
import { ago, bytes, chip, count, empty, failure, h, header, line, paint, short, skeleton, status, swap, syntheticTag, toast, when } from "../ui.js";
import * as viewer from "../viewer-dialog.js";

const stateChip = (job) => chip(job.state, { complete: "ok", running: "run", error: "bad" }[job.state] || "wait");

/** The stages of one world as dots: recorded, built, cleaned. */
function stagesOf(job, cleaning) {
  const built = job.state === "complete" ? "done" : job.state === "error" ? "bad" : "now";
  const clean = job.state !== "complete" ? null : live.cleanState(job.job_id);
  const cleaned = cleaning ? "now" : clean?.state === "cleaned" ? "done" : clean?.state === "failed" ? "bad" : "todo";
  return [
    { label: "Recorded", state: "done", note: live.captureOf(job.job_id)?.name || "from photos" },
    { label: "Built", state: built, note: built === "done" ? `${count(job.status?.splat_count ?? job.status?.point_count)} ${job.status?.splat_count != null ? "splats" : "points"}` : live.messageOf(job) || job.state },
    { label: "Cleaned", state: cleaned, note: cleaning ? `${live.progressOf(cleaning)}% · ${live.messageOf(cleaning)}` : cleaned === "done" ? `${count(clean.summary?.gaussians_removed)} splats removed`
        : cleaned === "bad" ? clean.error || "the clean-up failed" : "not yet" },
  ];
}

export function worlds(root) {
  const list = h("div", { class: "list" });
  root.append(header("Worlds", "Measured 3D reconstructions of real places, in metres, gravity up. Each one comes from a recording.",
    h("a", { class: "button", href: "#/recordings" }, "Make one from a recording")), list);
  function update(store) {
    if (locked()) return paint(list, [["locked", () => empty("Enter the access key (bottom left) to see worlds.")]]);
    if (store.jobsError && !store.jobs) return paint(list, [["err", () => failure(`Couldn't load worlds: ${store.jobsError}`, live.refresh)]]);
    if (!store.jobs) return paint(list, [["load", () => skeleton(4)]]);
    const items = store.jobs.filter((j) => j.kind === "spatial" && j.state !== "error");
    if (!items.length) return paint(list, [["empty", () => empty("No worlds yet. Upload a recording and press Make 3D world.", h("a", { class: "button primary", href: "#/recordings" }, "Go to recordings"))]]);
    const cleans = live.activeCleans();
    paint(list, items.map((j) => {
      const cleaning = cleans.get(j.job_id), stages = stagesOf(j, cleaning), source = live.captureOf(j.job_id);
      const key = JSON.stringify([j.job_id, j.state, live.progressOf(j), live.messageOf(j), stages.map((s) => s.state), live.titleOf(j), cleaning && live.progressOf(cleaning)]);
      return [key, () => h("a", { class: "item", href: j.state === "complete" ? `#/worlds/${j.job_id}` : `#/runs/${j.job_id}` },
        line(stages),
        h("span", { class: "item-main" },
          h("span", { class: "item-title" }, live.titleOf(j), source && chip(live.deviceOf(source.summary), "off"), live.rentedTag(j) && chip(live.rentedTag(j), "run"), live.isSyntheticCapture(source) && syntheticTag("Computer-made test scene, not a real capture")),
          h("span", { class: "item-meta" }, h("span", { class: "mono" }, short(j.job_id)), h("span", { title: when(j.submitted_at) }, ago(j.submitted_at)),
            j.state === "complete" ? h("span", {}, stages[1].note) : h("span", {}, live.messageOf(j)),
            cleaning && h("span", {}, `Cleaning: ${live.progressOf(cleaning)}%`))),
        h("span", { class: "item-side" }, j.state === "complete" ? null : stateChip(j),
          j.state === "complete" ? null : Object.assign(h("progress", { max: 100, "aria-label": "Progress" }), { value: live.progressOf(j) })))];
    }));
  }
  return { update };
}

const k = (n) => count(n ?? 0);
function reportRows(r) {
  const sp = r.splat || {}, wf = typeof r.wall_fill === "object" && r.wall_fill ? r.wall_fill : {};
  const parts = [["floating in the air", sp.removed_air], ["hidden behind surfaces", sp.removed_hidden], ["streaks across edges", sp.removed_streak],
    ["spots on walls and ceilings", sp.removed_spot], ["inside walls", sp.removed_inside], ["dark edge-on blotches", sp.removed_edge_on]].filter(([, n]) => n);
  const fill = (wf.filled_m2 || 0) + (wf.ceiling_filled_m2 || 0);
  const mb = r.mesh?.before, ma = r.mesh?.after;
  return [
    ["Splats", `${k(sp.gaussians_in)} → ${k(sp.gaussians_out)} (${k((sp.gaussians_in ?? 0) - (sp.gaussians_out ?? 0))} removed)`],
    ...parts.map(([name, n]) => [`  ${name}`, k(n)]),
    mb && ma && ["Mesh pieces", `${k(mb.pieces)} → ${k(ma.pieces)}`],
    mb && ma && ["Open mesh edges", `${mb.open_border_m} m → ${ma.open_border_m} m`],
    r.mesh?.steps?.holes?.triangles_added != null && ["Holes closed", `${k(r.mesh.steps.holes.triangles_added)} triangles added (interpolated, not measured)`],
    r.points?.after != null && ["Dense point cloud", `${k(r.points.after)} points`],
    r.point_source_0 && ["Point source", r.point_source_0],
    r.photo_walls?.points ? ["Photo surfaces", `${Math.round(r.photo_walls.wall_m2 || 0)} m² of wall, ${Math.round(r.photo_walls.level_m2 || 0)} m² of floor and ceiling: LiDAR shape, photo colour (${r.photo_walls.mode})`] : null,
    ["Gap fill overlay", fill ? `${Math.round(fill)} m² the LiDAR measured, colour inpainted, kept in separate files` : typeof r.wall_fill === "string" ? r.wall_fill : "none"],
  ].filter(Boolean);
}

export function world(root, id) {
  let job = null, error = "", fetched = 0, report = null, disposed = false;
  const head = h("div"), track = h("div", { class: "block" }), actions = h("div", { class: "row", style: "margin-bottom:10px" });
  const cleanBox = h("section", { class: "panel" }), filesBox = h("section", { class: "panel" }), simBox = h("section", { class: "block" });
  const note = status();
  root.append(h("a", { class: "back", href: "#/worlds" }, "← All worlds"), head, track, actions, note,
    h("div", { class: "cols", style: "margin-top:24px" }, h("div", {}, cleanBox, h("div", { style: "height:28px" }), simBox), filesBox));

  async function load() {
    fetched = Date.now();
    try { job = await getJSON(`/jobs/${id}`); error = ""; }
    catch (e) { error = e.message; }
    if (disposed) return;
    const reportFile = (job?.artifacts || []).find((a) => /\/clean\/clean_report\.json$/.test(a.name));
    if (reportFile && report?.url !== reportFile.url) {
      try { report = { url: reportFile.url, data: await getJSON(reportFile.url) }; } catch { report = null; }
    } else if (!reportFile) report = null;
    if (!disposed) update(live.store);
  }

  async function startClean(button) {
    button.disabled = true;
    note.textContent = "Starting the clean-up…";
    try {
      const made = await postJob("clean", { source_job_id: id });
      note.replaceChildren("Clean-up queued. It runs when the GPU queue is free, so it never slows a fit. ", h("a", { href: `#/runs/${made.job_id}` }, "Follow it"));
      toast("Clean-up queued");
      live.refresh();
    } catch (e) {
      note.textContent = e.status === 404 ? "This server doesn't have the clean-up job yet: it needs one restart to pick it up."
        : `Couldn't start the clean-up: ${e.message}`;
      button.disabled = false;
    }
  }

  function update(store) {
    if (locked()) return swap(head, "locked", () => empty("Enter the access key (bottom left) to see this world."));
    const cleaning = live.activeCleans().get(id);
    if (Date.now() - fetched > (cleaning ? 8000 : 30000) || (!job && !error && !fetched)) load();
    if (error && !job) return swap(head, `e${error}`, () => failure(`Couldn't load this world: ${error}`, load));
    if (!job) return swap(head, "load", () => skeleton(3));
    const source = live.captureOf(id), art = job.artifacts || [];
    const has = (pattern) => art.some((a) => pattern.test(a.name));
    swap(head, JSON.stringify([live.titleOf(job), job.state, source?.name]), () => header(live.titleOf(job),
      [`World ${short(id)}`, source ? `from ${live.deviceOf(source.summary)} recording ${source.name}` : null, `built ${ago(job.submitted_at)}`].filter(Boolean).join(", ")));
    const stages = stagesOf(job, cleaning);
    swap(track, JSON.stringify(stages), () => line(stages, { big: true, label: "This world's stages" }));
    const views = job.state === "complete" ? viewer.viewsOf(job) : [];
    swap(actions, JSON.stringify([job.state, views.map((v) => v.id)]), () => job.state !== "complete"
      ? [h("a", { class: "button", href: `#/runs/${id}` }, "See the run")]
      : [h("button", { type: "button", class: "primary", onclick: () => viewer.open(job) }, "Open in 3D"),
         views.some((v) => v.id === "cinematic") && h("button", { type: "button", onclick: () => viewer.open(job, "cinematic") }, "Play the fly-through"),
         h("a", { class: "button", href: `#/twin/${id}` }, "Put a robot in it"),
         h("a", { class: "button quiet", href: `#/runs/${id}` }, "Run details and log")]);

    // ---- clean-up
    const detail = has(/\/scene-detail\.ply$/), cleaned = has(/\/clean\/scene-clean\.spz$/) || has(/\/clean\/clean_report\.json$/);
    swap(cleanBox, JSON.stringify([detail, cleaned, cleaning?.job_id, cleaning && live.progressOf(cleaning), cleaning && live.messageOf(cleaning), report?.url, job.state]), () => {
      const button = h("button", { type: "button", class: cleaned ? null : "primary", disabled: !detail || Boolean(cleaning) || job.state !== "complete",
        onclick: (event) => startClean(event.currentTarget) }, cleaned ? "Clean again" : "Clean this world");
      return [h("h2", {}, "Clean-up"),
        h("p", { class: "panel-lead" }, "Removes splats floating in the air, streaks and wall spots, drops loose mesh pieces and closes small holes. It writes new files next to the originals and never changes what was captured."),
        cleaning ? h("div", { class: "field" }, Object.assign(h("progress", { max: 100, "aria-label": "Clean-up progress" }), { value: live.progressOf(cleaning) }),
          h("p", { class: "note" }, live.messageOf(cleaning) || "Waiting in line behind the running job", " · ", h("a", { href: `#/runs/${cleaning.job_id}` }, "details"))) : null,
        h("div", { class: "row" }, button, cleaned && chip("Cleaned", "ok"),
          !detail && h("span", { class: "hint", style: "margin:0" }, "Needs a detail mesh, which only LiDAR worlds have for now.")),
        report ? h("dl", { class: "kv", style: "margin-top:16px" }, reportRows(report.data).flatMap(([name, value]) =>
          [h("dt", { style: name.startsWith("  ") ? "padding-left:16px" : null }, name.trim()), h("dd", {}, value)])) : null,
        report && ((report.data.wall_fill?.filled_m2 || 0) + (report.data.wall_fill?.ceiling_filled_m2 || 0) > 0)
          ? h("p", { class: "note" }, syntheticTag(), " The gap fill is an overlay you can switch off in the 3D view: its place is measured by the LiDAR, its colour is inpainted. It is never merged into the measured files.") : null,
        h("div", { class: "limits" }, h("p", {}, "What it can't do: sharpen. Renders are about 40 % as sharp as the photos, and that comes from the fit, not from clean-up."),
          h("p", {}, "Photo surfaces close the gaps you see off the phone's path, and cost about 0.9 dB against held-out photos on the phone's path (corridor scan, measured). The original stays one button away in the 3D view."),
          h("p", {}, "Takes about 45 minutes on a large scan and waits its turn in the queue."))];
    });

    // ---- files
    const files = job.state === "complete" ? viewer.downloadsOf(job) : [];
    swap(filesBox, JSON.stringify(files.map((f) => f.url)), () => [h("h2", {}, "Files"),
      h("p", { class: "panel-lead" }, "Measured files first. Anything guessed is marked."),
      files.length ? h("div", { class: "files" }, files.map((f) => h("button", { type: "button", onclick: () => download(f, (t) => { fileNote.textContent = t; }) },
        h("span", {}, f.label), f.synthetic ? syntheticTag() : h("span", { class: "dim mono" }, bytes(f.bytes))))) : empty("No files yet."),
      fileNote]);

    // ---- robot runs made in this world
    const sims = art.filter((a) => /\/robot_sim\/[^/]+\/outcome\.json$/.test(a.name)).map((a) => {
      const name = a.name.split("/").slice(-2)[0], m = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)-(.+)-[0-9a-f]{6}$/.exec(name);
      const roll = art.find((b) => b.name === a.name.replace("outcome.json", "rollout.json"));
      return { name, robot: m?.[7] || "?", at: m ? `${m[1]}-${m[2]}-${m[3]} ${m[4]}:${m[5]} UTC` : "", outcome: a, bytes: roll?.bytes || 0 };
    }).filter((s) => s.bytes > 30000).reverse();  // tiny rollouts are placement checks, not runs
    swap(simBox, JSON.stringify(sims.map((s) => s.name)), () => [h("h2", {}, "Robot runs in this world"),
      sims.length ? h("div", { class: "list" }, sims.slice(0, 30).map((s) => {
        const out = h("span", { class: "item-meta" }, s.at);
        return h("div", { class: "item plain" },
          h("span", { class: "item-main" }, h("span", { class: "item-title" }, s.robot.toUpperCase().replace("_", "-"), syntheticTag("A simulated run, not captured data")), out),
          h("span", { class: "item-side" }, h("button", { type: "button", class: "quiet", onclick: async (event) => {
            event.currentTarget.disabled = true;
            try {
              const o = await getJSON(s.outcome.url);
              out.textContent = `${s.at} · ${o.goal ? (o.goal.reached ? `reached the goal in ${o.goal.reached_at_s} s` : `did not reach the goal (${o.failure_mode})`) : `walked ${o.distance_m} m`}`
                + ` · ${o.fell ? `fell at ${o.fell_at_s} s` : "stayed up"} · ${o.collisions.length ? `touched the scene (${o.collisions.length} body parts)` : "no contact"}`;
            } catch (e) { out.textContent = `Couldn't read the result: ${e.message}`; }
          } }, "Show result")));
      })) : empty("No robot has walked here yet.", h("a", { class: "button", href: `#/twin/${id}` }, "Put a robot in it"))]);
  }
  const fileNote = status();
  return { update, dispose: () => { disposed = true; } };
}
