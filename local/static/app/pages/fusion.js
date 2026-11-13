// Fuse: place a first-person Mentra glasses run inside an iPhone LiDAR recording's world (head pose per
// frame). The server's align job runs local/mentra_align.py: each glasses frame is matched against the
// iPhone frames and their depth; a frame it cannot place says so and gets no pose.
import { locked, postJob } from "../api.js";
import * as live from "../live.js";
import { ago, chip, empty, h, header, length, paint, skeleton, status } from "../ui.js";

export function fusion(root) {
  const box = h("div", { class: "list" });
  root.append(header("Fusion", "What the worker saw and did (Mentra glasses), placed in the room it happened in (iPhone LiDAR recording): a head pose for every glasses frame, in the room's own metres."),
    h("div", { class: "cols" }, h("section", { class: "block" }, h("h2", {}, "Glasses runs"), box),
      h("section", { class: "panel" }, h("h2", {}, "Good to know"),
        h("div", { class: "limits", style: "margin-top:8px" },
          h("p", {}, "Pick the iPhone recording made in the same place. A wrong place comes back as \"no match\", never as a guessed pose."),
          h("p", {}, "The two devices' clocks only agree to about a second, so frames are matched by what they show, not by time."),
          h("p", {}, "Hands lifted into 3D and a fused task episode are the next step; today this gives the head poses (mentra_poses.json).")))));
  function row(c, phones, results) {
    const pick = h("select", { id: `w-${c.capture_id}`, "aria-label": "iPhone recording of the same place" }, phones.map((p) => h("option", { value: p.capture_id }, live.recordingName(p))));
    const out = status();
    const go = h("button", { type: "button", class: "primary", disabled: !phones.length, onclick: async () => {
      go.disabled = true;
      try {
        const job = await postJob("align", { iphone_capture_id: pick.value, mentra_capture_id: c.capture_id });
        out.replaceChildren("Queued. ", h("a", { href: `#/runs/${job.job_id}` }, "Follow it"));
        live.refresh();
      } catch (e) { out.textContent = e.status === 404 ? "Alignment needs the server update: one restart turns it on." : `Couldn't start: ${e.message}`; }
      finally { go.disabled = false; }
    } }, "Align");
    return h("div", { class: "item plain", style: "align-items:start" },
      h("div", { class: "item-main" }, h("div", { class: "item-title" }, live.recordingName(c)),
        h("div", { class: "item-meta" }, h("span", {}, length(c.summary?.duration_s)), h("span", {}, `${c.summary?.video?.frames ?? 0} frames`), h("span", {}, ago(c.uploaded_at))),
        results.map((j) => h("div", { class: "item-meta" }, j.state === "complete"
          ? chip(`${j.status?.summary?.ok ?? "?"} of ${j.status?.summary?.frames ?? "?"} frames placed`, (j.status?.summary?.ok || 0) > 0 ? "ok" : "bad")
          : chip(j.state === "error" ? "alignment failed" : `aligning, ${live.progressOf(j)}%`, j.state === "error" ? "bad" : "run"),
          h("a", { href: `#/runs/${j.job_id}` }, j.state === "complete" ? "poses and details" : "details"))),
        h("div", { class: "row", style: "margin-top:6px" }, h("div", { style: "min-width:220px;flex:1" }, pick), go), out));
  }
  function update(store) {
    if (locked()) return paint(box, [["locked", () => empty("Enter the access key (bottom left) first.")]]);
    if (!store.captures || !store.jobs) return paint(box, [["load", () => skeleton(3)]]);
    const glasses = store.captures.filter((c) => live.deviceOf(c.summary) === "Mentra");
    const phones = store.captures.filter((c) => c.summary?.has_depth && live.deviceOf(c.summary) !== "Mentra");
    if (!glasses.length) return paint(box, [["e", () => empty("No glasses runs yet. Upload a mentra-glasses zip under Recordings.", h("a", { class: "button", href: "#/recordings" }, "Go to recordings"))]]);
    const aligns = store.jobs.filter((j) => j.kind === "align");
    paint(box, glasses.map((c) => {
      const mine = aligns.filter((j) => (j.status?.mentra_capture_id || live.requestOf(j).mentra_capture_id) === c.capture_id);
      return [JSON.stringify([c.capture_id, phones.length, mine.map((j) => [j.job_id, j.state, live.progressOf(j)])]), () => row(c, phones, mine)];
    }));
  }
  return { update };
}
