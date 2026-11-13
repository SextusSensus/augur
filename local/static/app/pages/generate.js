// Generate: the generative engines. Everything made here is synthetic and labelled so: 3D objects, 360°
// panoramas, worlds from a panorama, cinematic fly-throughs of a world. Plus the raw job form for experts.
import { api, bytes, fileToBase64, locked, postJob, putFile, safeName } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, h, header, paint, short, skeleton, status, syntheticTag, toast } from "../ui.js";
import * as viewer from "../viewer-dialog.js";

const TEMPLATES = {
  spatial: [{}, "Attach 8 or more overlapping photos of one scene (Recordings is easier for capture zips)."],
  cinematic: [{ source_job_id: "", preset: "orbit", duration: 8 }, "source_job_id: a finished world. Presets: orbit, dolly, crane, drone; 3-30 s."],
  panorama: [{ prompt: "a sunlit reading room with oak shelves" }, "40-75 minutes on 8-12 GB cards, needs ~32 GB of system RAM."],
  worldgen: [{ panorama_url: "/outputs/<panorama job id>-panorama-8k.png" }, "The image_url of a finished panorama, or attach one 2:1 panorama."],
  object: [{ mode: "text", prompt: "a brass desk lamp", quality: "high" }, "Modes: text, image (one image), scan (12-240 photos or one video)."],
  clean: [{ source_job_id: "" }, "source_job_id: a finished LiDAR world with a detail mesh."],
};
const KINDS = new Set(["object", "panorama", "worldgen", "framecrafter", "viewcrafter"]);

function form(title, lead, fields, submitLabel, onSubmit) {
  const out = status(), button = h("button", { type: "submit", class: "primary" }, submitLabel);
  const node = h("form", { class: "panel", onsubmit: async (event) => {
    event.preventDefault();
    if (locked()) { out.textContent = "Enter the access key first (bottom left)."; return; }
    button.disabled = true;
    try { await onSubmit(out); } catch (e) { out.textContent = `Couldn't start it: ${e.message}`; } finally { button.disabled = false; live.refresh(); }
  } }, h("h2", {}, title), h("p", { class: "panel-lead" }, lead), fields, button, out);
  return node;
}

export function generate(root) {
  // object
  const mode = (v) => h("label", { class: "choice" }, h("input", { type: "radio", name: "obj-mode", value: v, checked: v === "text" }), v === "text" ? "From a description" : "From one photo");
  const prompt = h("textarea", { id: "obj-prompt", maxlength: 1600, placeholder: "a brass desk lamp" });
  const photo = h("input", { id: "obj-photo", type: "file", accept: "image/png,image/jpeg,image/webp" });
  const quality = h("select", { id: "obj-q" }, h("option", { value: "preview" }, "Preview (250k faces, 2K textures)"), h("option", { value: "high", selected: true }, "High (1M faces, 4K textures)"), h("option", { value: "ultra" }, "Ultra (2M faces, 8K textures)"));
  const textBox = h("div", { class: "field" }, h("label", { for: "obj-prompt" }, "Description"), prompt);
  const photoBox = h("div", { class: "field", hidden: true }, h("label", { for: "obj-photo" }, "Photo of a single object, whole and uncropped"), photo);
  const modes = h("div", { class: "field", onchange: () => { const m = modes.querySelector("input:checked").value; textBox.hidden = m !== "text"; photoBox.hidden = m !== "image"; } }, mode("text"), mode("image"));
  const objectForm = form("A 3D object", "A textured mesh of one thing, from words or a photo.", [modes, textBox, photoBox, h("div", { class: "field" }, h("label", { for: "obj-q" }, "Quality"), quality)], "Make the object", async (out) => {
    const m = modes.querySelector("input:checked").value, text = prompt.value.trim(), file = photo.files[0];
    if (m === "text" && text.length < 3) throw new Error("describe the object in a few words");
    if (m === "image" && !file) throw new Error("choose a photo");
    const files = m === "image" ? { [safeName(file.name, "reference.png")]: await fileToBase64(file) } : {};
    const job = await postJob("object", { mode: m, quality: quality.value, ...(m === "text" ? { prompt: text } : {}) }, files);
    out.textContent = `Object ${short(job.job_id)} is in line.`; prompt.value = ""; photo.value = "";
  });
  // panorama
  const pano = h("textarea", { id: "pano-prompt", maxlength: 2000, placeholder: "a sunlit reading room with oak shelves" });
  const panoForm = form("A 360° panorama", "A full surround image of a place you describe. It can become a 3D world. Takes 40-75 minutes.",
    h("div", { class: "field" }, h("label", { for: "pano-prompt" }, "Describe the place"), pano), "Render the panorama", async (out) => {
      const text = pano.value.trim();
      if (text.length < 3) throw new Error("describe the place in a few words");
      const job = await postJob("panorama", { prompt: text });
      out.textContent = `Panorama ${short(job.job_id)} is in line.`; pano.value = "";
    });
  // cinematic
  const worldPick = h("select", { id: "cin-world" });
  const preset = h("select", { id: "cin-preset" }, ["orbit", "dolly", "crane", "drone"].map((p) => h("option", { value: p }, p)));
  const secs = h("input", { id: "cin-secs", type: "number", min: 3, max: 30, value: 8 });
  const cineForm = form("A fly-through video", "A generated camera move through one of your worlds. The frames are made up between the captured views.",
    h("div", { class: "fields" }, h("div", { class: "field" }, h("label", { for: "cin-world" }, "World"), worldPick),
      h("div", { class: "field" }, h("label", { for: "cin-preset" }, "Camera move"), preset), h("div", { class: "field" }, h("label", { for: "cin-secs" }, "Seconds"), secs)),
    "Make the fly-through", async (out) => {
      if (!worldPick.value) throw new Error("pick a finished world");
      const job = await postJob("cinematic", { source_job_id: worldPick.value, preset: preset.value, duration: Number(secs.value) });
      out.textContent = `Fly-through ${short(job.job_id)} is in line.`;
    });
  // raw
  const kind = h("select", { id: "raw-kind", onchange: () => fill() }, Object.keys(TEMPLATES).map((k) => h("option", { value: k }, k)));
  const body = h("textarea", { id: "raw-body", class: "code", spellcheck: false }), rawHint = h("p", { class: "hint" }), rawFiles = h("input", { id: "raw-files", type: "file", multiple: true });
  const fill = () => { const [request, hint] = TEMPLATES[kind.value]; body.value = JSON.stringify(request, null, 2); rawHint.textContent = hint; };
  fill();
  const rawForm = form("Any job, by hand", "For experts: the server's own request format, every option it accepts.",
    [h("div", { class: "field" }, h("label", { for: "raw-kind" }, "Kind"), kind), h("div", { class: "field" }, h("label", { for: "raw-body" }, "Request (JSON)"), body, rawHint),
     h("div", { class: "field" }, h("label", { for: "raw-files" }, "Files"), rawFiles)], "Submit the job", async (out) => {
      let request;
      try { request = JSON.parse(body.value || "{}"); } catch (e) { throw new Error(`the request isn't valid JSON (${e.message})`); }
      const chosen = [...rawFiles.files], files = {};
      const total = chosen.reduce((s, f) => s + f.size, 0);
      if (kind.value !== "spatial" && total > 180 * 1048576) throw new Error(`files total ${bytes(total)}; the server takes about 190 MB per job once encoded`);
      if (kind.value === "spatial" && chosen.length) {
        const batch = crypto.randomUUID().replace(/-/g, ""), urls = [];
        for (const [i, f] of chosen.entries()) {
          out.textContent = `Uploading photo ${i + 1} of ${chosen.length}…`;
          urls.push((await putFile(`/uploads/${batch}/${encodeURIComponent(`${String(i).padStart(4, "0")}-${safeName(f.name)}`)}`, f)).url);
        }
        request = { ...request, image_urls: [...(request.image_urls || []), ...urls] };
      } else for (const f of chosen) files[safeName(f.name)] = await fileToBase64(f);
      const job = await postJob(kind.value, request, files);
      out.replaceChildren(`Submitted ${job.kind} ${short(job.job_id)}. `, h("a", { href: `#/runs/${job.job_id}` }, "Follow it"));
    });

  const list = h("div", { class: "list" });
  root.append(header("Generate", "Made by generative models, not captured. Useful for tests and backgrounds; never mixed into the measured data."),
    h("div", { class: "cols" }, h("section", { class: "block" }, h("h2", {}, "Made so far"), list),
      h("div", { style: "display:grid;gap:20px" }, objectForm, panoForm, cineForm, h("details", { class: "more" }, h("summary", {}, "Any job, by hand"), rawForm))));

  async function worldFromPano(job, button) {
    button.disabled = true;
    try { const w = await postJob("worldgen", { panorama_url: job.status?.image_url }); toast(`World ${short(w.job_id)} from the panorama is in line`); }
    catch (e) { toast(`Couldn't make the world: ${e.message}`, "bad"); }
    finally { button.disabled = false; live.refresh(); }
  }

  function update(store) {
    if (locked()) return paint(list, [["locked", () => empty("Enter the access key (bottom left) first.")]]);
    if (!store.jobs) return paint(list, [["load", () => skeleton(3)]]);
    const worlds = store.jobs.filter((j) => j.kind === "spatial" && j.state === "complete");
    const key = worlds.map((w) => w.job_id).join();
    if (worldPick.dataset.key !== key) {
      const keep = worldPick.value;
      worldPick.dataset.key = key;
      worldPick.replaceChildren(...(worlds.length ? worlds.map((w) => h("option", { value: w.job_id }, `${live.titleOf(w)} (${short(w.job_id)})`)) : [h("option", { value: "" }, "No finished worlds yet")]));
      if (keep) worldPick.value = keep;
    }
    const items = store.jobs.filter((j) => KINDS.has(j.kind));
    if (!items.length) return paint(list, [["empty", () => empty("Nothing generated yet.")]]);
    paint(list, items.map((j) => [JSON.stringify([j.job_id, j.state, live.progressOf(j), live.titleOf(j)]), () => h("div", { class: "item plain" },
      h("span", { class: "item-main" }, h("span", { class: "item-title" }, live.titleOf(j), syntheticTag(), j.state !== "complete" && chip(j.state, j.state === "error" ? "bad" : "run")),
        h("span", { class: "item-meta" }, h("span", {}, live.kindName(j.kind)), h("span", { class: "mono" }, short(j.job_id)), h("span", {}, ago(j.submitted_at)),
          j.state !== "complete" && h("span", {}, live.messageOf(j)))),
      h("span", { class: "item-side" }, h("div", { class: "row" },
        j.state === "complete" && h("button", { type: "button", class: "primary", onclick: () => viewer.open(j, j.kind === "panorama" ? "image" : undefined) }, j.kind === "panorama" ? "View" : "Open in 3D"),
        j.state === "complete" && j.kind === "panorama" && h("button", { type: "button", onclick: (e) => worldFromPano(j, e.currentTarget) }, "Make a 3D world"),
        h("a", { class: "button quiet", href: `#/runs/${j.job_id}` }, "Details"))))]));
  }
  return { update };
}
