// Capture: upload recordings (iPhone capture app or Mentra Live glasses zips) and start 3D worlds from them.
import { bytes, locked, postJSON, postJob, putFile, safeName } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, failure, h, header, length, paint, short, skeleton, status, syntheticTag, toast, when } from "../ui.js";

const FILTERS = [["all", "All"], ["iPhone", "iPhone"], ["Mentra", "Mentra glasses"]];

export function recordings(root) {
  let filter = "all";
  const file = h("input", { id: "capture-file", type: "file", accept: ".zip,application/zip" });
  const size = h("span", { class: "hint mono", style: "margin:0" });
  const meter = h("progress", { max: 100, hidden: true, "aria-label": "Upload progress" });
  const note = status();
  const send = h("button", { type: "submit", class: "primary" }, "Upload recording");
  const drop = h("div", { class: "drop" },
    h("label", { for: "capture-file", style: "margin:0;color:var(--text);font-size:15px" }, "Drop a zipped run here, or choose one"),
    file,
    h("p", { class: "hint", style: "margin:0" }, "iPhone: Files › On My iPhone › Capture › Runs, long-press the run, Compress. Mentra: the mentra-glasses-….zip from the phone."),
    h("div", { class: "row" }, send, size), meter, note);
  const form = h("form", { onsubmit: (event) => { event.preventDefault(); upload(); } }, drop);
  const chosen = () => {
    const f = file.files[0];
    size.textContent = f ? bytes(f.size) : "";
    note.textContent = f && !/\.zip$/i.test(f.name) ? "That isn't a .zip. Zip the run folder first." : "";
  };
  file.addEventListener("change", chosen);
  drop.addEventListener("dragover", (event) => { event.preventDefault(); drop.classList.add("over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("over"));
  drop.addEventListener("drop", (event) => {
    event.preventDefault();
    drop.classList.remove("over");
    const f = event.dataTransfer.files[0];
    if (!f) return;
    const list = new DataTransfer();
    list.items.add(f);
    file.files = list.files;
    chosen();
  });

  async function upload() {
    const f = file.files[0];
    if (locked()) { note.textContent = "Enter the access key first (bottom left)."; return; }
    if (!f) { note.textContent = "Choose a run .zip first."; file.focus(); return; }
    send.disabled = true; meter.hidden = false; meter.value = 0;
    note.textContent = `Uploading ${f.name}…`;
    try {
      const body = await putFile(`/captures/${encodeURIComponent(safeName(f.name, "capture.zip"))}`, f, { contentType: "application/zip",
        onProgress: (loaded, total) => { meter.value = (100 * loaded) / total; note.textContent = `Uploading ${f.name}: ${bytes(loaded)} of ${bytes(total)}`; },
        onSent: () => { meter.removeAttribute("value"); note.textContent = "Uploaded. Unpacking and checking the run…"; } });
      const problems = body.summary?.problems?.length || 0;
      note.textContent = `Uploaded ${body.name}${problems ? `. ${problems} problem${problems > 1 ? "s" : ""} found, listed on it below` : ""}.`;
      file.value = ""; size.textContent = "";
      live.refreshCaptures();
    } catch (error) { note.textContent = `Couldn't upload: ${error.message}`; }
    finally { meter.hidden = true; send.disabled = false; }
  }

  const filters = h("div", { class: "filters", role: "group", "aria-label": "Show" }, FILTERS.map(([id, label]) =>
    h("button", { type: "button", "aria-pressed": String(id === filter), onclick: (event) => {
      filter = id;
      for (const b of filters.children) b.setAttribute("aria-pressed", String(b === event.currentTarget));
      update(live.store);
    } }, label)));
  const list = h("div", { class: "list" });
  root.append(header("Recordings", "Everything recorded on site. An iPhone run gives the measured room (video, poses, LiDAR depth). A Mentra run gives what the worker saw and did with their hands."),
    h("div", { class: "cols" }, h("section", { class: "block" }, filters, list), h("section", { class: "block" }, h("h2", {}, "Add a recording"), form)));

  function card(c) {
    const s = c.summary || {}, video = s.video || {}, device = live.deviceOf(s);
    const jobs = (c.jobs || []).map((id) => live.job(id)).filter(Boolean);
    const out = status();
    const frames = h("input", { type: "number", min: 3, max: 100, value: 24, id: `n-${c.capture_id}` });
    const geometry = h("select", { id: `g-${c.capture_id}` }, h("option", { value: "" }, "Automatic"), h("option", { value: "lidar" }, "LiDAR depth"), h("option", { value: "da3" }, "Estimated from photos"));
    const pick = h("select", { id: `p-${c.capture_id}` }, h("option", { value: "" }, "Automatic"), h("option", { value: "time" }, "Evenly in time"), h("option", { value: "pose" }, "Spread by camera position"));
    const fps = h("input", { type: "number", min: 0.5, max: 15, step: 0.5, placeholder: "4", id: `f-${c.capture_id}` });
    const cap = h("input", { type: "number", min: 3, max: 1000, placeholder: "600", id: `c-${c.capture_id}` });
    const side = h("input", { type: "number", min: 64, max: 4096, step: 64, placeholder: "auto", id: `s-${c.capture_id}` });
    const make = h("button", { type: "button", class: "primary", disabled: !(video.frames >= 3) }, "Make 3D world");
    make.addEventListener("click", async () => {
      const n = Number(frames.value);
      if (!(n >= 3 && n <= 100)) { out.textContent = "Photos: pick 3 to 100."; return; }
      const body = { frames: n };
      if (geometry.value) body.geometry = geometry.value;
      if (pick.value) body.frame_pick = pick.value;
      if (fps.value) body.fit_fps = Number(fps.value);
      if (cap.value) body.fit_frames = Number(cap.value);
      if (side.value) body.gaussian_render_max_side = Number(side.value);
      make.disabled = true;
      out.textContent = "Starting…";
      try {
        const job = await postJSON(`/captures/${c.capture_id}/jobs/spatial`, body);
        out.replaceChildren("Started. The server first picks sharp, well-spread frames (a few minutes for a long 4K run). ",
          h("a", { href: `#/runs/${job.job_id}` }, "Follow it"));
        toast(`World ${short(job.job_id)} started from ${live.recordingName(c)}`);
        live.refreshCaptures(); live.refresh();
      } catch (error) { out.textContent = `Couldn't start the world: ${error.message}`; }
      finally { make.disabled = false; }
    });
    // What it shows (the task text of its training episodes), and adding it to a dataset.
    const task = h("input", { type: "text", maxlength: 200, value: c.label?.task || "", placeholder: "e.g. carry a box down the corridor", id: `t-${c.capture_id}` });
    const dataset = h("input", { type: "text", maxlength: 64, placeholder: "dataset name, e.g. warehouse-v1", id: `d-${c.capture_id}`, pattern: "[A-Za-z0-9][A-Za-z0-9._-]*" });
    const dataOut = status();
    const refuse = (error) => error.status === 404 ? "This server doesn't have that yet: it needs one restart to pick up the update." : error.message;
    const saveLabel = async () => { await postJSON(`/captures/${c.capture_id}/label`, { task: task.value.trim(), tags: c.label?.tags || [] }); };
    const save = h("button", { type: "button", onclick: async () => {
      try { await saveLabel(); dataOut.textContent = "Saved."; live.refreshCaptures(); } catch (error) { dataOut.textContent = `Couldn't save: ${refuse(error)}`; }
    } }, "Save");
    const add = h("button", { type: "button", onclick: async () => {
      if (task.value.trim().length < 1) { dataOut.textContent = "Say what the recording shows first."; task.focus(); return; }
      if (!dataset.checkValidity() || !dataset.value) { dataOut.textContent = "Dataset name: letters, digits, dots, dashes."; dataset.focus(); return; }
      add.disabled = true;
      try {
        await saveLabel();
        const job = await postJob("export", { capture_id: c.capture_id, dataset: dataset.value, task: task.value.trim() });
        dataOut.replaceChildren(`Queued as an episode of ${dataset.value}. `, h("a", { href: `#/runs/${job.job_id}` }, "Follow it"));
        live.refresh();
      } catch (error) { dataOut.textContent = `Couldn't add it: ${refuse(error)}`; }
      finally { add.disabled = false; }
    } }, "Add to dataset");
    const fact = (ok, text) => chip(text, ok ? "measured" : "off", ok ? `Has ${text}` : `No ${text}`);
    const lab = (text, input) => h("div", { class: "field" }, h("label", { for: input.id }, text), input);
    return h("article", { class: "item plain", "aria-label": c.name, style: "align-items:start" },
      h("div", { class: "item-main" },
        h("div", { class: "item-title" }, live.recordingName(c), device && chip(device, "off", device === "Mentra" ? "Mentra Live glasses recording" : "iPhone capture app recording"),
          s.synthetic && syntheticTag("Computer-made test scene from the test suite, not a real capture")),
        h("div", { class: "item-meta" }, h("span", {}, length(s.duration_s)), h("span", {}, `${video.frames ?? 0} frames`), video.width && h("span", {}, `${video.width}×${video.height}`),
          video.segments > 1 && h("span", {}, `${video.segments} segments`), s.device && h("span", {}, s.device),
          h("span", { title: when(c.uploaded_at) }, `${bytes(c.bytes)}, uploaded ${ago(c.uploaded_at)}`)),
        h("div", { class: "facts", style: "margin-top:4px" }, fact(video.frames > 0, "video"), fact(s.has_poses, "poses"), fact(s.has_intrinsics, "intrinsics"),
          fact(s.has_depth, "LiDAR depth"), fact(s.imu_samples > 0, "IMU"), fact(s.has_mesh, "mesh")),
        s.problems?.length ? h("ul", { class: "problems", "aria-label": "Problems found" }, s.problems.map((p) => h("li", {}, p))) : null,
        jobs.length ? h("div", { class: "item-meta", style: "margin-top:4px" }, "Worlds:", jobs.map((j) =>
          h("a", { href: j.state === "complete" ? `#/worlds/${j.job_id}` : `#/runs/${j.job_id}`, class: "mono" }, `${short(j.job_id)} (${j.state})`))) : null,
        device === "Mentra" ? h("p", { class: "hint" }, "A glasses run is not a room scan. It becomes a 3D twin of the wearer under ", h("a", { href: "#/workers" }, "Workers"),
          "; to place it in an iPhone world, use ", h("a", { href: "#/fusion" }, "Fusion"), ".") : null,
        h("details", { class: "more", style: "margin-top:6px" }, h("summary", {}, c.label?.task ? `Task: ${c.label.task}` : "Label it and add it to a dataset"),
          h("div", { class: "field" }, h("label", { for: task.id }, "What does it show?"), h("div", { class: "row" }, h("div", { style: "flex:1;min-width:200px" }, task), save)),
          h("div", { class: "field" }, h("label", { for: dataset.id }, "Training dataset"), h("div", { class: "row" }, h("div", { style: "flex:1;min-width:200px" }, dataset), add)),
          dataOut),
        device !== "Mentra" && h("details", { class: "more" }, h("summary", {}, "World settings"),
          h("div", { class: "fields" }, lab("Photos for the first pass", frames), lab("Geometry from", geometry), lab("Pick frames", pick),
            lab("Fit frames per second", fps), lab("Most frames to fit", cap), lab("Fit image size (px)", side))),
        out),
      h("div", { class: "item-side" }, device === "Mentra" ? h("a", { class: "button primary", href: "#/workers" }, "Make worker twin") : make));
  }

  function update(store) {
    if (locked()) return paint(list, [["locked", () => empty("Enter the access key (bottom left) to see recordings.")]]);
    if (store.capturesError && !store.captures) return paint(list, [["err", () => failure(`Couldn't load recordings: ${store.capturesError}`, live.refreshCaptures)]]);
    if (!store.captures) return paint(list, [["load", () => skeleton(4)]]);
    const shown = store.captures.filter((c) => filter === "all" || live.deviceOf(c.summary) === filter);
    if (!shown.length) return paint(list, [[`empty-${filter}`, () => empty(filter === "all" ? "No recordings yet. Upload a zipped run to begin." : `No ${filter} recordings yet.`)]]);
    paint(list, shown.map((c) => [JSON.stringify([c.capture_id, c.label?.task, c.jobs, (c.jobs || []).map((id) => live.job(id)?.state)]), () => card(c)]));
  }
  return { update };
}
