// Backend manzilini o'zgartiring (Render bergan URL, oxirida "/" yo'q):
const API = "https://med-docs.onrender.com";
const DISEASES = ["ORVI", "Gripp", "Pnevmoniya", "Bronxit", "COVID-19", "Boshqa"];
const $ = id => document.getElementById(id);
let key = sessionStorage.getItem("ak") || "", range = "today", timer, ctl;

const iso = d => new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

async function api(path, opts = {}) {
  const r = await fetch(API + path, { ...opts, headers: { "X-Access-Key": key } });
  if (r.status === 401) { logout(); throw new Error("Kalit noto'g'ri yoki eskirgan"); }
  if (!r.ok) throw new Error(r.status === 404 ? "Fayl topilmadi" : "Server xatosi (" + r.status + ")");
  return r;
}

function logout() { sessionStorage.removeItem("ak"); key = ""; $("app").hidden = true; $("login").hidden = false; }
function show() { $("login").hidden = true; $("app").hidden = false; load(); }

$("loginForm").onsubmit = async e => {
  e.preventDefault(); key = $("key").value.trim(); $("loginErr").textContent = "Tekshirilmoqda...";
  try { await api("/api/files?date=1900-01-01"); sessionStorage.setItem("ak", key); $("loginErr").textContent = ""; show(); }
  catch (err) { $("loginErr").textContent = err.message.includes("Kalit") ? "Kalit noto'g'ri" : "Serverga ulanib bo'lmadi. Bir daqiqadan keyin qayta urinib ko'ring (server uyg'onayotgan bo'lishi mumkin)."; }
};
$("logout").onclick = logout;

$("disease").innerHTML += DISEASES.map(d => `<option>${d}</option>`).join("");
document.querySelectorAll(".chip").forEach(b => b.onclick = () => { range = b.dataset.r; $("date").value = ""; load(); });
$("date").onchange = () => { range = $("date").value ? "date" : "all"; load(); };
$("disease").onchange = () => load();
$("q").oninput = () => { clearTimeout(timer); timer = setTimeout(load, 350); };

async function load() {
  document.querySelectorAll(".chip").forEach(b => b.classList.toggle("on", b.dataset.r === range));
  const p = new URLSearchParams(), now = new Date();
  if (range === "today") p.set("date", iso(now));
  else if (range === "week") p.set("date_from", iso(new Date(now - 6 * 864e5)));
  else if (range === "date") p.set("date", $("date").value);
  if ($("q").value.trim()) p.set("q", $("q").value.trim());
  if ($("disease").value) p.set("disease", $("disease").value);
  ctl?.abort(); ctl = new AbortController();
  $("status").innerHTML = '<span class="spin"></span> Yuklanmoqda...'; $("list").innerHTML = "";
  try {
    const items = await (await api("/api/files?" + p, { signal: ctl.signal })).json();
    $("status").textContent = items.length ? `${items.length} ta fayl` : "Fayl topilmadi. Filtrni o'zgartiring yoki «Hammasi» ni bosing.";
    $("list").innerHTML = items.map(f => `<li class="item">
      <div class="top"><span class="pat">${esc(f.patient || "—")}</span><span class="date">${esc(f.date)}</span></div>
      <span class="dis">${esc(f.disease || "—")}</span>
      <div class="fname">${esc(f.name)}</div>
      ${f.note ? `<div class="note">${esc(f.note)}</div>` : ""}
      <div class="acts"><button class="btn" data-v="${f.id}">Ko'rish</button><button class="btn primary" data-d="${f.id}">Yuklab olish</button></div></li>`).join("");
    window._items = Object.fromEntries(items.map(f => [f.id, f]));
  } catch (e) { if (e.name !== "AbortError") $("status").textContent = "⚠️ " + e.message; }
}

$("list").onclick = async e => {
  const b = e.target.closest("button"); if (!b) return;
  const id = b.dataset.v || b.dataset.d, f = window._items[id], old = b.textContent;
  b.disabled = true; b.innerHTML = '<span class="spin"></span>';
  try {
    const blob = await (await api(`/api/files/${id}/download` + (b.dataset.v ? "?inline=true" : ""))).blob();
    const url = URL.createObjectURL(blob);
    if (b.dataset.d) { const a = Object.assign(document.createElement("a"), { href: url, download: f.name }); a.click(); setTimeout(() => URL.revokeObjectURL(url), 6e4); }
    else openViewer(f, blob, url);
  } catch (err) { alert(err.message); }
  b.disabled = false; b.textContent = old;
};

function openViewer(f, blob, url) {
  $("vname").textContent = f.name;
  $("vbody").innerHTML = blob.type === "application/pdf" ? `<iframe src="${url}"></iframe>`
    : blob.type.startsWith("image/") ? `<img src="${url}" alt="">`
    : `<div class="nopv">Bu fayl turini brauzerda ko'rsatib bo'lmaydi.<br>«Yuklab olish» tugmasidan foydalaning.</div>`;
  $("viewer").hidden = false; $("viewer")._url = url;
}
$("vclose").onclick = () => { $("viewer").hidden = true; $("vbody").innerHTML = ""; URL.revokeObjectURL($("viewer")._url); };

if (key) show();
