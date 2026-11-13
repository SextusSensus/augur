// Overview: the pipeline as one line, with what is at each stage and what needs you next.
import { locked } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, h, header, short, swap } from "../ui.js";

export function overview(root) {
  const hero = h("ol", { class: "hero-line", "aria-label": "Pipeline" });
  const now = h("div", { class: "list" }), next = h("div", { class: "list" });
  root.append(
    header("Augur", "Recordings of real work become measured 3D worlds, robots walk them, and the result becomes training data."),
    h("div", { class: "hero" }, hero),
    h("div", { class: "cols even" },
      h("section", { class: "block" }, h("h2", {}, "Happening now"), now),
      h("section", { class: "block" }, h("h2", {}, "Worth doing next"), next)));

  function update(store) {
    if (locked()) return swap(now, "locked", () => empty("Enter the access key (bottom left) to see this server's work."));
    const jobs = store.jobs || [], caps = store.captures || [];
    const worlds = jobs.filter((j) => j.kind === "spatial" && j.state === "complete");
    const building = jobs.filter((j) => j.kind === "spatial" && !live.TERMINAL.has(j.state));
    const mentra = caps.filter((c) => live.deviceOf(c.summary) === "Mentra").length;
    const stage = (step, big, what, hint, href, state) => h("li", { class: state }, h("a", { href },
      h("span", { class: "node" }), h("span", { class: "step" }, step), h("span", { class: "big" }, String(big)),
      h("span", { class: "what" }, what), h("span", { class: "next" }, hint)));
    swap(hero, JSON.stringify([caps.length, worlds.length, building.length, mentra]), () => [
      stage("Capture", store.captures ? caps.length : "–", "recordings", `${caps.length - mentra} iPhone · ${mentra} Mentra`, "#/recordings", caps.length ? "has" : ""),
      stage("Ground", store.jobs ? worlds.length : "–", "3D worlds", building.length ? `${building.length} being built` : "measured, in metres", "#/worlds", building.length ? "live" : worlds.length ? "has" : ""),
      stage("Fuse", mentra && worlds.length ? mentra : "–", "glasses runs to place", "first-person into the world", "#/fusion", ""),
      stage("Twin", worlds.length || "–", "worlds robots can walk", "8 robots, real policies", "#/twin", worlds.length ? "has" : ""),
      stage("Refine", "–", "datasets", "LeRobot episodes", "#/datasets", "")]);

    const active = jobs.filter((j) => !live.TERMINAL.has(j.state));
    swap(now, JSON.stringify(active.map((j) => [j.job_id, j.state, live.progressOf(j), live.messageOf(j)])), () => active.length
      ? active.map((j) => h("a", { class: "item plain", href: `#/runs/${j.job_id}` },
          h("span", { class: "item-main" }, h("span", { class: "item-title" }, live.titleOf(j), chip(j.state, j.state === "running" ? "run" : "wait")),
            h("span", { class: "item-meta" }, live.messageOf(j))),
          h("span", { class: "item-side" }, Object.assign(h("progress", { max: 100, "aria-label": "Progress" }), { value: live.progressOf(j) }))))
      : empty("Nothing is running. The GPU is free."));

    const todo = [];
    for (const c of caps) if (!(c.jobs || []).some((id) => live.job(id)) && (c.summary?.video?.frames || 0) >= 3)
      todo.push([`#/recordings`, `Make a 3D world from ${live.recordingName(c)}`, `Uploaded ${ago(c.uploaded_at)}, no world yet`]);
    for (const w of worlds.slice(0, 6)) {
      const clean = live.cleanState(w.job_id);
      if (clean?.state === "none") todo.push([`#/worlds/${w.job_id}`, `Clean up ${live.titleOf(w)}`, `World ${short(w.job_id)} still has loose splats and mesh pieces`]);
    }
    const failed = jobs.filter((j) => j.state === "error").slice(0, 3);
    for (const j of failed) todo.push([`#/runs/${j.job_id}`, `Look at a failed run: ${live.titleOf(j)}`, j.status?.message || "It stopped with an error"]);
    swap(next, JSON.stringify(todo), () => todo.length
      ? todo.slice(0, 8).map(([href, title, meta]) => h("a", { class: "item plain", href },
          h("span", { class: "item-main" }, h("span", { class: "item-title" }, title), h("span", { class: "item-meta" }, meta))))
      : empty(caps.length ? "Nothing is waiting on you." : "Start by uploading a recording.", h("a", { class: "button primary", href: "#/recordings" }, "Upload a recording")));
  }
  return { update };
}
