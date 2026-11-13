// The full-screen 3D viewer: picks what a finished job can show (splat, points, mesh, cinematic, image),
// downloads it with progress and hands it to /static/viewer.js (splat / points / glb, walk mode, robot
// panel, synthetic-fill overlay). Closing or switching views aborts the session, which frees WebGL,
// workers and blob URLs: the GPU is shared with the fitting queue.
import { api, bytes, download, fetchBlob, getJSON } from "./api.js";
import { $, h } from "./ui.js";
import { titleOf } from "./live.js";

let session = null, handle = null, current = null;

function setStatus(text, progress) {  // progress: a percentage, null while busy, or "error" / "empty" for a message only
  $("viewer-status").hidden = text == null;
  $("viewer-message").textContent = text ?? "";
  $("viewer-message").classList.toggle("bad", progress === "error");
  const meter = $("viewer-progress");
  meter.hidden = typeof progress === "string";
  if (typeof progress === "number") meter.value = progress; else meter.removeAttribute("value");
}

const find = (job, pattern) => (job.artifacts || []).find((item) => pattern.test(item.name));

/** What a finished job can show, from its artifact list. A cleaned world (clean/) shows its clean splat,
 *  points and mesh first, labelled CLEANED, and keeps the originals one button away. */
export function viewsOf(job) {
  const f = (pattern) => find(job, pattern);
  const scene = { viewer_camera: job.status?.viewer_camera, up: job.status?.up };
  const reconstruction = f(/\/reconstruction\.json$/);
  const spz = f(/^spatial-jobs\/[0-9a-f]{32}\/scene\.spz$/);
  const fitted = f(/\/scene-splat\.ply$/) || f(/^worlds\/[^/]+-world\.ply$/), splat = spz || fitted || f(/\/scene\.splat$/);
  const splats = job.status?.splat_count || 0;
  const cleanSpz = f(/^spatial-jobs\/[0-9a-f]{32}\/clean\/scene-clean\.spz$/);
  const cleanCloud = f(/^spatial-jobs\/[0-9a-f]{32}\/clean\/scene-points-clean-web\.ply$/);
  const cleanModel = f(/^spatial-jobs\/[0-9a-f]{32}\/clean\/scene-detail-clean\.glb$/);
  const cleanFill = f(/^spatial-jobs\/[0-9a-f]{32}\/clean\/scene-clean-fill\.spz$/);  // SYNTHETIC: an overlay the viewer labels
  const cloud = cleanCloud || f(/\/scene\.ply$/), cinematic = f(/\/cinematic\.mp4$/);
  const model = cleanModel || f(/^(?!.*\/clean).*\.glb$/);
  const imageName = `panoramas/${String(job.status?.image_url || "").split("/").pop()}`;
  const image = job.kind === "panorama" && ((job.artifacts || []).find((item) => item.name === imageName) || f(/^panoramas\/.+\.(png|jpe?g|webp)$/i));
  const cleaned = Boolean(cleanSpz || cleanCloud || cleanModel);
  const variant = (isClean) => cleaned ? (isClean ? "cleaned" : "original") : job.kind === "spatial" ? "uncleaned" : null;
  const robots = job.kind === "spatial" ? { api, jobId: job.job_id } : null;  // robot panel in the splat and points views
  const collision = f(/^spatial-jobs\/[0-9a-f]{32}\/collision\.json$/);
  const original = f(/\/scene\.ply$/), originalModel = f(/^(?!.*\/clean).*\.glb$/);
  const splatView = (id, label, item, format, fill = null) => ({ id, label, item, viewer: "splat", reconstruction, variant: variant(item === cleanSpz),
    options: { format, scene, fill: fill && ((signal) => fetchBlob(fill, signal)),
               shDegree: splats > 2.5e6 ? 1 : 2,  // SH costs GPU memory the fitting queue shares
               robots },
    collision, walk: f(/\/walk_path\.json$/), manifest: f(/^worlds\/[^/]+-world\.json$/), preparing: "Building the splat scene…" });
  return [
    cleanSpz && splatView("splat", "Splat (clean)", cleanSpz, "spz", cleanFill),
    splat && splatView(cleanSpz ? "splat-original" : "splat", cleanSpz ? "Original splat" : "Splat", splat, spz ? "spz" : fitted ? "ply" : "splat"),
    cloud && { id: "points", label: cleanCloud ? "Points (clean)" : "Points", item: cloud, viewer: "points", options: { scene, robots }, reconstruction, collision,
               variant: variant(cloud === cleanCloud), preparing: "Building the point cloud…" },
    cleanCloud && original && { id: "points-original", label: "Original points", item: original, viewer: "points", options: { scene, robots },
               reconstruction, collision, variant: variant(false), preparing: "Building the point cloud…" },
    model && { id: "glb", label: job.kind === "object" ? "Model" : cleanModel ? "Mesh (clean)" : "Mesh", item: model, viewer: "glb",
               variant: variant(model === cleanModel), options: job.kind === "object" ? {} : { direction: [0, 0, 1] }, preparing: "Decoding the model…" },
    cleanModel && originalModel && { id: "glb-original", label: "Original mesh", item: originalModel, viewer: "glb", variant: variant(false),
               options: { direction: [0, 0, 1] }, preparing: "Decoding the model…" },
    cinematic && { id: "cinematic", label: "Cinematic", item: cinematic, viewer: "media" },
    image && { id: "image", label: "Image", item: image, viewer: "media" },
  ].filter(Boolean);
}

/** The files of a finished job worth saving, with plain names; real and synthetic kept apart. */
export function downloadsOf(job) {
  const id = job.job_id, tag = `augur-${id.slice(0, 8)}`;
  const f = (pattern) => find(job, pattern);
  const named = (item, label, synthetic = false) => item && { ...item, label, synthetic, name: `${tag}-${item.name.split("/").pop()}` };
  const splatPly = f(/^spatial-jobs\/[0-9a-f]{32}\/scene-splat\.ply$/), splat = f(/^spatial-jobs\/[0-9a-f]{32}\/scene\.splat$/);
  return [
    named(splatPly || f(/^worlds\/[^/]+-world\.ply$/), "Splat (.ply)"),
    named(splat, "Compact splat (.splat)"),
    named(f(/^spatial-jobs\/[0-9a-f]{32}\/scene\.spz$/), "Compressed splat (.spz)"),
    named(f(/\/scene\.ply$/), "Point cloud (.ply)"),
    named(f(/^(?!.*\/clean).*\.glb$/), job.kind === "object" ? "Model (.glb)" : "Mesh (.glb)"),
    named(f(/\/clean\/scene-clean\.spz$/), "Clean splat (.spz)"),
    named(f(/\/clean\/scene-splat-clean\.ply$/), "Clean splat (.ply)"),
    named(f(/\/clean\/scene-detail-clean\.ply$/), "Clean mesh (.ply)"),
    named(f(/\/clean\/scene-detail-clean\.glb$/), "Clean mesh (.glb)"),
    named(f(/\/clean\/scene-detail-points-clean\.ply$/), "Dense point cloud (.ply, each point says its source)"),
    named(f(/\/clean\/clean_report\.json$/), "Clean-up report (.json)"),
    named(f(/\/clean\/scene-splat-clean-wallfill\.ply$/), "Guessed walls, splat (.ply)", true),
    named(f(/\/clean\/scene-detail-clean-wallfill\.ply$/), "Guessed walls, mesh (.ply)", true),
    (splatPly || splat) && { label: "Offline viewer (.zip)", url: `/jobs/${id}/viewer.zip`, name: `${tag}-viewer.zip` },
  ].filter(Boolean);
}

/** Open the viewer on a job; `start` picks the first view by id (splat, points, glb, cinematic, image). */
export async function open(job, start) {
  session?.abort();
  const mine = session = new AbortController();
  handle = null;
  $("viewer-title").textContent = `${titleOf(job)} · ${job.job_id.slice(0, 8)}`;
  $("viewer-modes").replaceChildren();
  $("viewer-reset").disabled = $("viewer-level").disabled = true;
  $("viewer-help").hidden = true;
  $("viewer-stage").replaceChildren();
  $("viewer-downloads").hidden = true;
  $("viewer-note").textContent = "";
  $("viewer-variant").hidden = true;
  if (!$("viewer").open) $("viewer").showModal();
  setStatus("Loading the world's files…", null);
  let views;
  try { current = await getJSON(`/jobs/${job.job_id}`, { signal: mine.signal }); views = viewsOf(current); }
  catch (error) { if (!mine.signal.aborted) setStatus(`Couldn't load this job: ${error.message}`, "error"); return; }
  if (mine.signal.aborted) return;
  if (!views.length) return setStatus("This job has nothing to show in 3D yet.", "empty");
  const files = downloadsOf(current);
  $("viewer-downloads").hidden = !files.length;
  $("viewer-download-list").replaceChildren(...files.map((file) => h("button", { type: "button", class: file.synthetic ? "synthetic-file" : null,
    onclick: () => { $("viewer-downloads").open = false; download(file, (text) => { $("viewer-note").textContent = text; }); } },
    file.label, file.synthetic ? h("span", { class: "chip synthetic" }, "Synthetic") : null)));
  $("viewer-modes").hidden = views.length < 2;
  $("viewer-modes").replaceChildren(...views.map((view) =>
    h("button", { type: "button", "aria-pressed": "false", dataset: { view: view.id }, onclick: () => show(view) }, view.label)));
  show(views.find((view) => view.id === start) || views[0]);
}

async function show(view) {
  session?.abort();
  const mine = session = new AbortController(), { signal } = mine;
  handle = null;
  $("viewer-reset").disabled = $("viewer-level").disabled = true;
  $("viewer-help").hidden = true;
  $("viewer-stage").replaceChildren();
  $("viewer-note").textContent = current?.kind === "spatial" && view.viewer === "glb" ? "Robots are in the Splat and Points views." : "";
  for (const button of $("viewer-modes").children) button.setAttribute("aria-pressed", String(button.dataset.view === view.id));
  $("viewer-variant").hidden = !view.variant;
  $("viewer-variant").className = `chip ${view.variant === "cleaned" ? "ok" : "off"}`;
  $("viewer-variant").textContent = { cleaned: "CLEANED", original: "ORIGINAL", uncleaned: "NOT CLEANED YET" }[view.variant] ?? "";
  const name = view.item.name.split("/").pop();
  try {
    setStatus(`Downloading ${name}…`, 0);
    const blob = await fetchBlob(view.item, signal, (loaded) =>
      setStatus(`Downloading ${name}: ${bytes(loaded)} of ${bytes(view.item.bytes)}`, (100 * loaded) / Math.max(view.item.bytes, 1)));
    if (view.viewer === "media") {
      if (!/^(video\/|image\/(png|jpeg|webp|gif)$)/.test(blob.type)) throw new Error(`${blob.type || "this file type"} can't be shown here`);
      const url = URL.createObjectURL(blob);
      signal.addEventListener("abort", () => URL.revokeObjectURL(url), { once: true });
      $("viewer-stage").append(blob.type.startsWith("video/")
        ? h("video", { src: url, controls: true, autoplay: true, muted: true, loop: true, playsInline: true })
        : h("img", { src: url, alt: $("viewer-title").textContent }));
    } else {
      setStatus(view.preparing, null);
      const options = { ...view.options, signal };
      if (view.manifest) {  // worldgen: its manifest has the start camera, in a y-up world
        const manifest = await getJSON(view.manifest.url, { signal });
        options.scene = { up: manifest.coordinate_system?.up,
          viewer_camera: { position: manifest.start?.position, look_at: manifest.start?.target, fov: manifest.start?.fov } };
      } else if (view.reconstruction) {
        const { viewer_camera, up, extrinsic } = await getJSON(view.reconstruction.url, { signal });
        const floor = view.collision && await getJSON(view.collision.url, { signal }).then((c) => c.floor?.height_m).catch(() => null);
        options.scene = { viewer_camera: viewer_camera || options.scene.viewer_camera, up: up || options.scene.up, extrinsic, floor_height: floor ?? null,
          walk_path: view.walk && await getJSON(view.walk.url, { signal }).catch(() => null) };
      }
      const viewers = await import("/static/viewer.js");
      const next = await viewers[view.viewer]($("viewer-stage"), blob, options);
      if (signal.aborted) return;
      handle = next;
      $("viewer-reset").disabled = $("viewer-level").disabled = false;
      $("viewer-help").hidden = false;
    }
    setStatus(null);
  } catch (error) {
    if (signal.aborted) return;
    mine.abort();
    const others = [...$("viewer-modes").children].filter((button) => button.dataset.view !== view.id).map((button) => button.textContent);
    setStatus(`Couldn't show the ${view.label.toLowerCase()}: ${error.message}.${others.length ? ` Try ${others.join(" or ")}.` : ""}`, "error");
  }
}

export function wire() {
  $("viewer").addEventListener("close", () => {
    if ($("viewer").open) return;  // the event comes a frame late; a reopened viewer already cleaned up
    session?.abort();
    session = handle = null;
    $("viewer-stage").replaceChildren();
  });
  $("viewer-close").addEventListener("click", () => $("viewer").close());
  $("viewer-reset").addEventListener("click", () => handle?.reset());
  $("viewer-level").addEventListener("click", () => handle?.level());
}
