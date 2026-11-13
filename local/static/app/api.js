// Talking to the Augur server (local/server.py). The access key lives in sessionStorage (this tab only;
// storage can be blocked, then it stays in memory). /health says whether the server wants a key at all.

const listeners = new Set();
export const auth = { key: "", rejected: false, required: null };  // required: from /health (null until known)
try { auth.key = sessionStorage.getItem("augur-key") || ""; } catch {}

export const onAuth = (fn) => { listeners.add(fn); return () => listeners.delete(fn); };
const changed = () => listeners.forEach((fn) => fn(auth));
export const locked = () => auth.required !== false && (!auth.key || auth.rejected);
export const authHeaders = () => (auth.key && auth.required !== false ? { Authorization: `Bearer ${auth.key}` } : {});

export function setKey(key) {
  auth.key = key.trim();
  auth.rejected = false;
  try { auth.key ? sessionStorage.setItem("augur-key", auth.key) : sessionStorage.removeItem("augur-key"); } catch {}
  changed();
}
export function setRequired(required) {
  if (auth.required === required) return;
  auth.required = required;
  changed();
}

/** fetch with the key; throws Error(server's own error text) on anything but 2xx. */
export async function api(path, options = {}) {
  const response = await fetch(path, { ...options, headers: { ...(options.headers || {}), ...authHeaders() } });
  if (response.status === 401) {
    auth.rejected = true;
    changed();
    throw new Error("The server rejected the access key.");
  }
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try { detail = (await response.json()).error || detail; } catch {}
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return response;
}
export const getJSON = async (path, options) => (await api(path, options)).json();
export const postJSON = async (path, body, options = {}) => (await api(path, {
  ...options, method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
export const postJob = (kind, request, files = {}) => postJSON(`/jobs/${kind}`, { request, files });

/** A file listed by the server ({url, bytes}) as a Blob, with download progress. */
export async function fetchBlob(item, signal, onProgress = () => {}) {
  const response = await api(item.url, { signal });
  const reader = response.body.getReader(), chunks = [];
  let loaded = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return new Blob(chunks, { type: response.headers.get("Content-Type") || "" });
    chunks.push(value);
    loaded += value.length;
    onProgress(loaded);
  }
}

/** Save a server file. With no key the browser streams it itself; with a key it goes through fetch. */
export async function download(item, note = () => {}) {
  const name = item.name.split("/").pop();
  if (auth.required === false) {
    Object.assign(document.createElement("a"), { href: item.url, download: name }).click();
    note(`Downloading ${name}; your browser shows the progress.`);
    return;
  }
  try {
    note(`Downloading ${name}…`);
    const blob = await fetchBlob(item, undefined, (loaded) => note(`Downloading ${name}: ${bytes(loaded)}${item.bytes ? ` of ${bytes(item.bytes)}` : ""}`));
    const url = URL.createObjectURL(new Blob([blob], { type: "application/octet-stream" }));  // never rendered here
    Object.assign(document.createElement("a"), { href: url, download: name }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
    note(`Downloaded ${name}.`);
  } catch (error) { note(`Couldn't download ${name}: ${error.message}`); }
}

/** PUT a file with upload progress (fetch has none). Resolves with the JSON body on `expect` status. */
export function putFile(path, file, { contentType = "application/octet-stream", expect = 201, onProgress = () => {}, onSent = () => {} } = {}) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", path);
    for (const [name, value] of Object.entries(authHeaders())) xhr.setRequestHeader(name, value);
    xhr.setRequestHeader("Content-Type", contentType);
    xhr.upload.onprogress = (event) => event.lengthComputable && onProgress(event.loaded, event.total);
    xhr.upload.onload = onSent;
    xhr.onerror = () => reject(new Error("the connection dropped (is the file over the server's size cap?)"));
    xhr.onload = () => {
      let body = {};
      try { body = JSON.parse(xhr.responseText); } catch {}
      if (xhr.status === 401) { auth.rejected = true; changed(); return reject(new Error("The server rejected the access key.")); }
      if (xhr.status !== expect) return reject(new Error(body.error || `${xhr.status} ${xhr.statusText}`));
      resolve(body);
    };
    xhr.send(file);
  });
}

/** Names the server accepts for uploads and files: [A-Za-z0-9][A-Za-z0-9._-]{0,127}. */
export function safeName(name, fallback = "file") {
  const cleaned = String(name).replace(/[^A-Za-z0-9._-]/g, "_").replace(/^[^A-Za-z0-9]+/, "").slice(0, 128);
  return cleaned || fallback;
}

export function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",", 2)[1] || "");
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

export const bytes = (n) => n == null ? "" : n < 1024 ? `${n} B` : n < 1048576 ? `${(n / 1024).toFixed(1)} KB`
  : n < 1073741824 ? `${(n / 1048576).toFixed(1)} MB` : `${(n / 1073741824).toFixed(2)} GB`;
