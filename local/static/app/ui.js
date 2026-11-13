// Small DOM and formatting helpers shared by every page. Strings always become text nodes (no HTML injection).

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "dataset") Object.assign(node.dataset, value);
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  append(node, children);
  return node;
}
function append(node, children) {
  for (const child of children) {
    if (child == null || child === false) continue;
    if (Array.isArray(child)) append(node, child);
    else node.append(child);
  }
}

export const $ = (id) => document.getElementById(id);

// ---- formatting -----------------------------------------------------------------------------------
export { bytes } from "./api.js";
export function ago(seconds) {
  if (!seconds) return "";
  const s = Math.max(0, Date.now() / 1000 - seconds);
  return s < 60 ? "just now" : s < 3600 ? `${Math.floor(s / 60)} min ago` : s < 86400 ? `${Math.floor(s / 3600)} h ago`
    : s < 7 * 86400 ? `${Math.floor(s / 86400)} d ago` : new Date(seconds * 1000).toLocaleDateString();
}
export const when = (seconds) => seconds ? new Date(seconds * 1000).toLocaleString() : "";
export function length(s) {
  if (s == null) return "length unknown";
  return s < 90 ? `${s.toFixed(1)} s` : s < 5400 ? `${Math.floor(s / 60)} min ${Math.round(s % 60)} s` : `${(s / 3600).toFixed(1)} h`;
}
export const count = (n) => n == null ? "" : n >= 1e6 ? `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)} M` : n >= 1e4 ? `${Math.round(n / 1e3)} k` : n.toLocaleString();
export const short = (id) => String(id || "").slice(0, 8);
export const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

// ---- small components -----------------------------------------------------------------------------
/** A status chip. tone: ok | run | wait | bad | off | measured */
export const chip = (text, tone = "off", title) => h("span", { class: `chip ${tone}`, title }, text);
export const syntheticTag = (title = "Made by a generative model or a simulator, not captured: never mixed into real data") =>
  h("span", { class: "chip synthetic", title }, "Synthetic");
export function bar(value, label) {  // value: 0-100, or null while busy
  const node = h("progress", { max: 100, "aria-label": label });
  if (value != null) node.value = value;
  return node;
}
export const empty = (text, action) => h("div", { class: "empty" }, h("p", {}, text), action);
export const failure = (text, retry) => h("div", { class: "empty bad", role: "alert" }, h("p", {}, text),
  retry && h("button", { type: "button", onclick: retry }, "Try again"));
export const skeleton = (rows = 3) => h("div", { class: "skeleton-list", "aria-busy": "true", "aria-label": "Loading" },
  Array.from({ length: rows }, () => h("div", { class: "skeleton" })));
export const status = (props = {}) => h("p", { class: "note", role: "status", "aria-live": "polite", ...props });

/** Page header: title, one line about what the page is for, actions on the right. */
export function header(title, lead, ...actions) {
  return h("header", { class: "page-head" },
    h("div", { class: "page-title" }, h("h1", { tabindex: "-1" }, title), lead && h("p", { class: "lead" }, lead)),
    actions.length ? h("div", { class: "page-actions" }, actions) : null);
}
export const section = (title, ...children) => h("section", { class: "block" }, title && h("h2", {}, title), children);

/** Keyed update: a child whose key is unchanged stays in the DOM, so polling never steals focus. */
export function paint(box, items) {  // items: [[key, build], ...]
  const old = new Map([...box.children].map((node) => [node.dataset.key, node]));
  const wanted = new Set(items.map(([key]) => key));
  for (const node of [...box.children]) if (!wanted.has(node.dataset.key)) node.remove();
  let previous = null;
  for (const [key, build] of items) {
    let node = old.get(key);
    if (!node) { node = build(); node.dataset.key = key; }
    const position = previous ? previous.nextSibling : box.firstChild;
    if (node !== position) box.insertBefore(node, position);
    previous = node;
  }
}

/** Replace a box's content only when its key changed (cheap idempotent re-render). */
export function swap(box, key, build) {
  if (box.dataset.key === key) return;
  box.dataset.key = key;
  box.replaceChildren(...[build()].flat().filter(Boolean));
}

let toastBox = null;
export function toast(text, tone = "ok") {
  toastBox ??= document.getElementById("toasts");
  const node = h("div", { class: `toast ${tone}` }, text);
  toastBox.append(node);
  setTimeout(() => node.remove(), 6000);
}

/** The lifecycle line: a run's stages as dots on a line, like the capture track it came from.
 *  stages: [{label, state: done|now|bad|todo|none, note, href}] */
export function line(stages, { big = false, label = "Stages" } = {}) {
  const list = h("ol", { class: `line${big ? " big" : ""}`, "aria-label": label });
  for (const stage of stages) {
    const text = `${stage.label}: ${stage.note || { done: "done", now: "in progress", bad: "failed", todo: "not yet", none: "not available" }[stage.state]}`;
    const dot = h("span", { class: "dot", "aria-hidden": "true" });
    const body = big
      ? [dot, h("span", { class: "stage-name" }, stage.label), stage.note && h("span", { class: "stage-note" }, stage.note)]
      : [dot, h("span", { class: "sr-only" }, text)];
    list.append(h("li", { class: stage.state, title: big ? null : text },
      stage.href && big ? h("a", { href: stage.href }, body) : body));
  }
  return list;
}
