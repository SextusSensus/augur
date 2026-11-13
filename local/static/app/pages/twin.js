// Twin: robots in the measured worlds. The simulation runs on the server (CPU MuJoCo, each robot's own
// published walking policy); the 3D view places the robot, sends it somewhere and plays the run back.
import { getJSON, locked } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, failure, h, header, paint, short, skeleton, swap, syntheticTag } from "../ui.js";
import * as viewer from "../viewer-dialog.js";

export function twin(root, worldId) {
  let robots = null, robotsError = "";
  const robotBox = h("div", { class: "table-wrap" }), worldBox = h("div", { class: "list" });
  root.append(header("Robots", "Put a humanoid in a measured world, click where it should walk, and watch the real policy do it. Every run is saved with all joint angles, speeds and torques."),
    h("div", { class: "cols" },
      h("section", { class: "block" }, h("h2", {}, "Pick a world"), worldBox),
      h("div", {},
        h("section", { class: "panel" }, h("h2", {}, "How it works"),
          h("ol", { style: "margin:8px 0 0;padding-left:20px;color:var(--muted);font-size:14px;display:grid;gap:6px" },
            h("li", {}, "Open a world. The robot panel is at the top right of the 3D view."),
            h("li", {}, "Press Place and click the floor. The server stands the robot there, clear of walls."),
            h("li", {}, "Press Walk to… (or click the robot) and click a spot. It plans a path and walks."),
            h("li", {}, "Play it back. The run is saved in the world's folder.")),
          h("p", { class: "note" }, syntheticTag("Simulated, not captured"), " Robot runs are simulations. They are labelled and never mixed into captured data.")),
        h("div", { style: "height:28px" }),
        h("section", { class: "panel" }, h("h2", {}, "Not built yet"),
          h("p", { class: "panel-lead", style: "margin:0" }, "Replaying a whole recorded route, objects to pick up, and policies trained from your own demos. Today the robots walk; they don't manipulate.")))),
    h("section", { class: "block", style: "margin-top:8px" }, h("h2", {}, "Robots on this server"), robotBox));

  async function loadRobots() {
    try { robots = (await getJSON("/robots")).robots; robotsError = ""; } catch (e) { robotsError = e.message; }
    update(live.store);
  }

  function update(store) {
    if (locked()) return paint(worldBox, [["locked", () => empty("Enter the access key (bottom left) first.")]]);
    if (!robots && !robotsError) { robotsError = " "; loadRobots(); }
    swap(robotBox, JSON.stringify([robots?.length, robotsError]), () => !robots
      ? (robotsError.trim() ? failure(`Couldn't load the robots: ${robotsError}`, loadRobots) : skeleton(3))
      : h("table", {}, h("thead", {}, h("tr", {}, h("th", {}, "Robot"), h("th", {}, "Type"), h("th", {}, "Can it walk?"), h("th", {}, "Flat-floor check"), h("th", {}, "Model and policy licence"))),
          h("tbody", {}, robots.map((r) => h("tr", {},
            h("td", {}, r.name), h("td", {}, r.kind),
            h("td", {}, r.has_policy ? chip("walks, real policy", "ok") : chip("stands only", "off", "No walking policy is downloaded for this robot")),
            h("td", {}, !r.flat_check ? "–" : r.flat_check.fell ? chip(`fell at ${r.flat_check.fell_at_s} s`, "bad") : r.has_policy ? `walked ${r.flat_check.displacement_m} m in 6 s` : "stood for 6 s"),
            h("td", { class: "muted", style: "font-size:13px" }, r.licence))))));
    if (!store.jobs) return paint(worldBox, [["load", () => skeleton(3)]]);
    const worlds = store.jobs.filter((j) => j.kind === "spatial" && j.state === "complete");
    if (!worlds.length) return paint(worldBox, [["empty", () => empty("No finished worlds yet. Robots need a world to stand in.", h("a", { class: "button primary", href: "#/recordings" }, "Make a world"))]]);
    paint(worldBox, worlds.map((j) => [JSON.stringify([j.job_id, live.titleOf(j), j.job_id === worldId]), () => h("div", { class: "item plain" },
      h("span", { class: "item-main" }, h("span", { class: "item-title" }, live.titleOf(j), j.job_id === worldId && chip("selected", "run")),
        h("span", { class: "item-meta" }, h("span", { class: "mono" }, short(j.job_id)), h("span", {}, ago(j.submitted_at)))),
      h("span", { class: "item-side" }, h("button", { type: "button", class: j.job_id === worldId ? "primary" : null, onclick: () => viewer.open(j) }, "Open with robots")))]));
  }
  return { update };
}
