// Lab Notes frontend: a static page that talks to the backend through nginx (/api/*).
const MAX = 500;
const $ = (id) => document.getElementById(id);
let allNotes = [];

async function api(path, options = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) {
    const detail = await res.json().then((j) => j.detail).catch(() => res.statusText);
    throw new Error(detail || res.status);
  }
  return res.status === 204 ? null : res.json();
}

function showError(msg) {
  $("error-message").textContent = msg || "";
  $("error-message").hidden = !msg;
}

function render() {
  const q = $("note-search").value.trim().toLowerCase();
  const notes = q ? allNotes.filter((n) => n.body.toLowerCase().includes(q)) : allNotes;
  $("notes-count").textContent = q
    ? `${notes.length} of ${allNotes.length}`
    : `${allNotes.length} ${allNotes.length === 1 ? "note" : "notes"}`;
  $("notes-empty").hidden = notes.length > 0;
  $("notes-empty").textContent = q ? "No notes match your search." : "No notes yet. Add your first one above.";
  $("notes-list").replaceChildren(...notes.map((n) => {
    const li = document.createElement("li");
    li.dataset.id = n.id;
    const no = document.createElement("span");
    no.className = "no";
    no.textContent = "#" + String(n.id).padStart(2, "0");
    const text = document.createElement("div");
    text.className = "text";
    text.textContent = n.body; // textContent, never innerHTML: notes are user input
    const time = document.createElement("time");
    time.textContent = new Date(n.created_at).toISOString().slice(0, 16).replace("T", " ") + " UTC";
    text.append(time);
    const del = document.createElement("button");
    del.className = "delete";
    del.textContent = "Delete";
    del.setAttribute("aria-label", "Delete note");
    del.onclick = () => run(() => api(`/api/notes/${n.id}`, { method: "DELETE" }));
    li.append(no, text, del);
    return li;
  }));
}

async function load() {
  try {
    allNotes = await api("/api/notes");
    render();
    showError("");
  } catch (e) {
    showError("Can't load notes: " + e.message);
  }
}

async function run(action) {
  try { await action(); await load(); } catch (e) { showError(e.message); }
}

async function health() {
  const dot = $("health-dot");
  try {
    const h = await api("/api/health");
    $("served-by").textContent = h.host;
    $("db-status").textContent = h.database;
    dot.className = "dot ok";
  } catch {
    $("served-by").textContent = "unreachable";
    $("db-status").textContent = "unreachable";
    dot.className = "dot bad";
    showError("Can't reach the database. Check that the backend and database are running.");
  }
}

function updateCounter() {
  const n = $("note-body").value.length;
  $("char-count").textContent = `${n} / ${MAX}`;
  $("char-count").classList.toggle("near", n > MAX - 50);
}

$("note-body").addEventListener("input", updateCounter);
$("note-search").addEventListener("input", render);

$("note-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = $("note-body").value.trim();
  if (!body) return;
  // Loading state: block double submits while the request is in flight (kept from the mid-term).
  const b = $("note-submit");
  b.disabled = true;
  b.textContent = "Adding...";
  await run(() => api("/api/notes", { method: "POST", body: JSON.stringify({ body }) }));
  $("note-body").value = "";
  updateCounter();
  b.disabled = false;
  b.textContent = "Add note";
});

load();
health();
