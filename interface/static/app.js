// Elderly Care Center — front end (vanilla JS, no build step)
const $ = (s, el = document) => el.querySelector(s);
const view = $("#view");
let META = {};
const lookups = {};   // table -> Map(value -> label)

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const pretty = (col) => col.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()).replace(/\bId\b/, "ID");
// FK columns show the referenced record, so drop the "ID" suffix for them
const colLabel = (c) => (c.fk ? pretty(c.name.replace(/_id$/, "")).replace(/^Med$/, "Medication") : pretty(c.name));

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" }, ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || res.statusText);
  return data;
}

function toast(msg) {
  const t = $("#toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(t._h);
  t._h = setTimeout(() => t.classList.remove("show"), 2400);
}

async function loadLookup(table) {
  const rows = await api(`/api/lookup/${table}`);
  lookups[table] = new Map(rows.map((r) => [String(r.value), r.label]));
  return rows;
}

function cell(col, value) {
  if (value === null || value === undefined) return '<span aria-label="empty">—</span>';
  if (col.fk && lookups[col.fk]) return esc(lookups[col.fk].get(String(value)) ?? value);
  if (col.name === "status") return `<span class="pill ${esc(value)}">${esc(value)}</span>`;
  if (col.name === "gender") return value === "M" ? "Male" : "Female";
  return esc(value);
}

// ------------------------------------------------------------------ dashboard
async function showDashboard() {
  const s = await api("/api/stats");
  view.innerHTML = `
    <h1>Dashboard</h1>
    <p class="sub">Live overview of the center</p>
    <div class="cards">
      <div class="card"><p class="label">Current residents</p><p class="value">${s.residents}</p></div>
      <div class="card"><p class="label">Hospitalized</p><p class="value">${s.hospitalized}</p></div>
      <div class="card"><p class="label">Free beds</p><p class="value">${s.beds_free} <small>/ ${s.beds_total}</small></p></div>
      <div class="card"><p class="label">Staff members</p><p class="value">${s.staff}</p></div>
      <div class="card"><p class="label">Active prescriptions</p><p class="value">${s.prescriptions}</p></div>
    </div>
    <div class="panels">
      <section class="panel" aria-labelledby="h-act">
        <h2 id="h-act">Latest activities</h2>
        <table><thead><tr><th>Activity</th><th>Date</th><th>Leader</th><th>Participants</th></tr></thead>
        <tbody>${s.upcoming.map((a) => `<tr><td>${esc(a.title)}</td><td>${esc(a.activity_date)} ${esc(a.start_time)}</td><td>${esc(a.leader)}</td><td>${a.participants}</td></tr>`).join("")}</tbody></table>
      </section>
      <section class="panel" aria-labelledby="h-vis">
        <h2 id="h-vis">Recent visits</h2>
        <table><thead><tr><th>Date</th><th>Visitor</th><th>Resident</th></tr></thead>
        <tbody>${s.recent_visits.map((v) => `<tr><td>${esc(v.visit_date)} ${esc(v.time_in)}</td><td>${esc(v.visitor_name)}</td><td>${esc(v.resident)}</td></tr>`).join("")}</tbody></table>
      </section>
    </div>`;
}

// ------------------------------------------------------------------ reports
async function showReports() {
  view.innerHTML = '<h1>Reports</h1><p class="sub">Loading…</p>';
  const reps = await api("/api/reports");
  view.innerHTML = `
    <h1>Reports</h1>
    <p class="sub">Every query in <code>sql/queries.sql</code>, run against the live database</p>
    <div class="panels">${reps.map((r) => `
      <section class="panel" aria-labelledby="rep-${r.id}">
        <h2 id="rep-${r.id}">${esc(r.id)}. ${esc(r.title)}</h2>
        <table><thead><tr>${r.columns.map((c) => `<th>${esc(pretty(c))}</th>`).join("")}</tr></thead>
        <tbody>${r.rows.length ? r.rows.map((row) => `<tr>${row.map((v) => `<td>${esc(v ?? "—")}</td>`).join("")}</tr>`).join("")
          : `<tr><td colspan="${r.columns.length}">No rows</td></tr>`}</tbody></table>
        <details><summary>Show SQL</summary><pre>${esc(r.sql)}</pre></details>
      </section>`).join("")}
    </div>`;
}

// ------------------------------------------------------------------ table CRUD
async function showTable(name) {
  const meta = META[name];
  const fkTables = [...new Set(meta.columns.filter((c) => c.fk).map((c) => c.fk))];
  await Promise.all(fkTables.map(loadLookup));
  const rows = await api(`/api/tables/${name}`);

  view.innerHTML = `
    <h1>${esc(meta.title)}</h1>
    <p class="sub">Table <code>${esc(name)}</code> · primary key (${meta.pk.map(esc).join(", ")})</p>
    <div class="toolbar">
      <input id="q" type="search" placeholder="Search ${esc(meta.title.toLowerCase())}…" aria-label="Search ${esc(meta.title)}">
      <button class="btn primary" id="add">+ Add</button>
      <span class="count" id="count"></span>
    </div>
    <div class="table-wrap">
      <table>
        <thead><tr>${meta.columns.map((c) => `<th scope="col">${esc(colLabel(c))}</th>`).join("")}<th scope="col"><span hidden>Actions</span></th></tr></thead>
        <tbody id="rows"></tbody>
      </table>
    </div>`;

  const render = () => {
    const q = $("#q").value.trim().toLowerCase();
    const shown = rows.filter((r) => !q || meta.columns.some((c) =>
      String(c.fk && lookups[c.fk] ? lookups[c.fk].get(String(r[c.name])) ?? r[c.name] : r[c.name] ?? "").toLowerCase().includes(q)));
    $("#rows").innerHTML = shown.map((r, i) => `
      <tr>${meta.columns.map((c) => `<td>${cell(c, r[c.name])}</td>`).join("")}
        <td class="row-actions">
          <button class="btn ghost small" data-edit="${rows.indexOf(r)}">Edit</button>
          <button class="btn danger small" data-del="${rows.indexOf(r)}">Delete</button>
        </td></tr>`).join("") || `<tr><td colspan="${meta.columns.length + 1}">No records</td></tr>`;
    $("#count").textContent = `${shown.length} of ${rows.length} records`;
  };
  render();
  $("#q").addEventListener("input", render);
  $("#add").addEventListener("click", () => openEditor(name, null));
  $("#rows").addEventListener("click", async (e) => {
    const ed = e.target.dataset.edit, del = e.target.dataset.del;
    if (ed !== undefined) openEditor(name, rows[ed]);
    if (del !== undefined) {
      const row = rows[del];
      const pk = Object.fromEntries(meta.pk.map((k) => [k, row[k]]));
      if (!confirm(`Delete this ${meta.title.replace(/s$/, "").toLowerCase()} record?`)) return;
      try {
        await api(`/api/tables/${name}`, { method: "DELETE", body: { pk } });
        toast("Deleted");
        showTable(name);
      } catch (err) { alert(err.message); }
    }
  });
}

function inputFor(col, value, editing) {
  const id = `f-${col.name}`;
  const req = col.required ? "required" : "";
  const lock = editing && col.pk ? "disabled" : "";
  const v = value ?? "";
  let control;
  if (col.fk) {
    const opts = [...(lookups[col.fk] || new Map())].map(([val, label]) =>
      `<option value="${esc(val)}" ${String(v) === val ? "selected" : ""}>${esc(label)}</option>`).join("");
    control = `<select id="${id}" name="${col.name}" ${req} ${lock}><option value="">— select —</option>${opts}</select>`;
  } else if (col.choices) {
    control = `<select id="${id}" name="${col.name}" ${req} ${lock}><option value="">— select —</option>${col.choices.map((c) =>
      `<option ${String(v) === c ? "selected" : ""}>${esc(c)}</option>`).join("")}</select>`;
  } else {
    const t = col.type.startsWith("DATE") ? "date" : col.type.startsWith("TIME") ? "time"
      : /INT|DEC|REAL|NUM/.test(col.type) ? "number" : "text";
    const step = col.type.startsWith("DEC") ? 'step="0.01"' : "";
    const hint = col.pk && !col.fk && !editing && meta_isAutoKey(col) ? 'placeholder="auto"' : "";
    control = `<input id="${id}" name="${col.name}" type="${t}" ${step} value="${esc(v)}" ${col.pk && !col.fk && !editing ? "" : req} ${lock} ${hint}>`;
  }
  return `<label for="${id}"><span class="${col.required ? "req" : ""}">${esc(colLabel(col))}</span>${control}</label>`;
}
const meta_isAutoKey = (col) => col.type === "INTEGER";

async function openEditor(name, row) {
  const meta = META[name];
  const editing = !!row;
  $("#editor-title").textContent = `${editing ? "Edit" : "Add"} — ${meta.title}`;
  $("#editor-fields").innerHTML = meta.columns.map((c) => inputFor(c, row?.[c.name], editing)).join("");
  $("#editor-error").hidden = true;
  const dlg = $("#editor");
  dlg.showModal();

  $("#editor-cancel").onclick = () => dlg.close();
  $("#editor-form").onsubmit = async (e) => {
    e.preventDefault();
    const values = {};
    for (const c of meta.columns) {
      const el = $(`#f-${c.name}`);
      if (!el.disabled) values[c.name] = el.value;
    }
    try {
      if (editing) {
        const pk = Object.fromEntries(meta.pk.map((k) => [k, row[k]]));
        await api(`/api/tables/${name}`, { method: "PUT", body: { pk, values } });
      } else {
        await api(`/api/tables/${name}`, { method: "POST", body: { values } });
      }
      dlg.close();
      toast(editing ? "Saved" : "Added");
      showTable(name);
    } catch (err) {
      const box = $("#editor-error");
      box.textContent = err.message;
      box.hidden = false;
    }
  };
}

// ------------------------------------------------------------------ routing
async function route() {
  const key = location.hash.slice(1) || "dashboard";
  document.querySelectorAll(".sidebar a").forEach((a) => {
    if (a.dataset.view === key) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  try {
    if (key === "dashboard") await showDashboard();
    else if (key === "reports") await showReports();
    else if (META[key]) await showTable(key);
    else await showDashboard();
  } catch (err) {
    view.innerHTML = `<h1>Something went wrong</h1><p class="error">${esc(err.message)}</p>`;
  }
  $("#main").focus({ preventScroll: true });
}

(async function init() {
  META = await api("/api/meta");
  $("#nav").insertAdjacentHTML("beforeend", Object.entries(META).map(([k, m]) =>
    `<li><a href="#${k}" data-view="${k}">${esc(m.title)}</a></li>`).join(""));
  window.addEventListener("hashchange", route);
  route();
})();
