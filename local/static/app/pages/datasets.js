// Refine: training datasets. Each episode is one recording exported as a LeRobot v3 dataset (video, poses,
// hand and gripper actions, validity masks, provenance) by the server's export job. Real and synthetic
// recordings never share a dataset.
import { getJSON, locked } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, failure, h, header, paint, plural, short, skeleton, syntheticTag } from "../ui.js";

export function datasets(root) {
  let list = null, error = "", fetched = 0, missing = false;
  const box = h("div", { class: "list" });
  root.append(header("Datasets", "Training data for robot policies, in the LeRobot v3 format. Add recordings from the Recordings page: label what each one shows, name a dataset, press Add to dataset."),
    h("div", { class: "cols" }, h("section", { class: "block" }, box),
      h("section", { class: "panel" }, h("h2", {}, "Good to know"),
        h("div", { class: "limits", style: "margin-top:8px" },
          h("p", {}, "Each episode is a complete one-episode LeRobot dataset in the dataset's episodes folder. Merge them with LeRobot's own tool when you train."),
          h("p", {}, "Robot runs from the twin are saved with all joints but are not episodes yet."),
          h("p", {}, "Training a policy from a dataset, and running it in the twin, are not built yet.")))));
  async function load() {
    fetched = Date.now();
    try { list = (await getJSON("/datasets")).datasets; error = ""; missing = false; }
    catch (e) { error = e.message; missing = e.status === 404; }
    update();
  }
  function update() {
    if (locked()) return paint(box, [["locked", () => empty("Enter the access key (bottom left) first.")]]);
    if (Date.now() - fetched > 15000) load();
    if (missing) return paint(box, [["missing", () => empty("Datasets need the server update: one restart turns them on.")]]);
    if (error && !list) return paint(box, [["err", () => failure(`Couldn't load datasets: ${error}`, load)]]);
    if (!list) return paint(box, [["load", () => skeleton(3)]]);
    const building = (live.store.jobs || []).filter((j) => j.kind === "export" && !live.TERMINAL.has(j.state));
    if (!list.length && !building.length) return paint(box, [["empty", () => empty("No datasets yet. Label a recording and add it to one.", h("a", { class: "button primary", href: "#/recordings" }, "Go to recordings"))]]);
    paint(box, [
      ...building.map((j) => [`b${j.job_id}${live.progressOf(j)}`, () => h("a", { class: "item plain", href: `#/runs/${j.job_id}` },
        h("span", { class: "item-main" }, h("span", { class: "item-title" }, live.titleOf(j), chip(j.state, "run")), h("span", { class: "item-meta" }, live.messageOf(j))))]),
      ...list.map((d) => [JSON.stringify([d.name, d.episodes.length]), () => h("div", { class: "item plain", style: "align-items:start" },
        h("div", { class: "item-main" },
          h("div", { class: "item-title" }, d.name, d.kind === "synthetic" ? syntheticTag("Made from synthetic test recordings") : chip("real captures", "measured")),
          h("div", { class: "item-meta" }, h("span", {}, plural(d.episodes.length, "episode")), h("span", {}, `${d.episodes.reduce((n, e) => n + (e.frames || 0), 0).toLocaleString()} frames`), h("span", {}, `started ${ago(d.created_at)}`)),
          h("details", { class: "more" }, h("summary", {}, "Episodes"), h("div", { class: "table-wrap" }, h("table", {},
            h("thead", {}, h("tr", {}, h("th", {}, "Task"), h("th", {}, "From"), h("th", { class: "num" }, "Frames"), h("th", {}, "Added"), h("th", {}, "Files"))),
            h("tbody", {}, d.episodes.map((e) => h("tr", {}, h("td", {}, e.task), h("td", {}, `${e.device === "mentra" ? "Mentra" : "iPhone"} ${short(e.capture_id)}`),
              h("td", { class: "num" }, String(e.frames ?? "")), h("td", {}, ago(e.added_at)), h("td", {}, h("a", { href: `#/runs/${e.job_id}` }, "open"))))))))))]),
    ]);
  }
  return { update };
}
