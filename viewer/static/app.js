"use strict";

// ---------- small helpers ----------
function $(id) { return document.getElementById(id); }
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }
function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function toHex(n) { return "0x" + (n >>> 0).toString(16).toUpperCase().padStart(8, "0"); }
function prettyBytes(n) {
  if (n < 1000) return n + " bytes";
  const units = ["KB", "MB", "GB", "TB"];
  let v = n;
  for (const u of units) {
    v /= 1000;
    if (v < 1000) return (v >= 100 ? v.toFixed(0) : v.toFixed(1)) + " " + u;
  }
  return v.toFixed(1) + " PB";
}
function parseOffsetInput(s) {
  s = (s || "").trim();
  if (!s) return null;
  const v = s.toLowerCase().startsWith("0x") ? parseInt(s.slice(2), 16) : parseInt(s, 10);
  return Number.isNaN(v) ? null : v;
}
function debounce(fn, ms) { let t = null; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
async function fetchJSON(url, opts) {
  const r = await fetch(url, opts);
  let j;
  try { j = await r.json(); } catch { j = null; }
  if (!r.ok) throw new Error((j && j.error) || `HTTP ${r.status}`);
  if (j && j.error) throw new Error(j.error);
  return j;
}

// ---------- ED722 projection (mirrors ntg/geometry.py) ----------
const ED722_ID = "ED722-angular-v1";
const ED722_MAXLAT = 85.0511287798066;
function ed722Geographic(x, y) { return { lon: x / 72000, lat: y * 0.000009 }; }
function ed722IsValid(x, y) {
  const g = ed722Geographic(x, y);
  return isFinite(g.lon) && isFinite(g.lat) && Math.abs(g.lon) <= 180 && Math.abs(g.lat) <= ED722_MAXLAT;
}
function ed722World(x, y) {
  const g = ed722Geographic(x, y);
  const lat = Math.min(ED722_MAXLAT, Math.max(-ED722_MAXLAT, g.lat)) * Math.PI / 180;
  return { x: (g.lon + 180) / 360, y: 0.5 + Math.log(Math.tan(Math.PI / 4 + lat / 2)) / (2 * Math.PI) };
}
function ed722NativeFromWorld(wx, wy) {
  const lon = wx * 360 - 180;
  const lat = Math.atan(Math.sinh((wy - 0.5) * 2 * Math.PI)) * 180 / Math.PI;
  return { x: lon * 72000, y: lat / 0.000009 };
}
function mapSupportsOSM(main) {
  return main.coordinateSystem === ED722_ID && main.points.length > 0 && main.points.every(p => ed722IsValid(p.x, p.y));
}

// ---------- global state ----------
const state = {
  group: "All internal files",
  search: "",
  tab: "map",
  itemId: null,
  currentItem: null,
  currentItemSize: 0,
  pageOffset: 0,
  discPath: "",
  discEpoch: 0,
};
const mapCache = {}; // itemId -> {main, neighborNames, neighborNote, neighbors:{}}
const mapState = { zoom: 1, pan: { x: 0, y: 0 }, pointer: null, selected: null, selectedEdge: null, highlightName: null };
let showOSM = false;
const osmCache = new Map(); // "z/x/y" -> {img?, status}

function isCurrentItem(id, epoch) {
  return state.itemId === id && state.discEpoch === epoch;
}

function resetDiscView() {
  state.discEpoch += 1;
  for (const id of Object.keys(mapCache)) delete mapCache[id];
  state.itemId = null;
  state.currentItem = null;
  state.currentItemSize = 0;
  state.pageOffset = 0;
  mapState.zoom = 1;
  mapState.pan = { x: 0, y: 0 };
  mapState.pointer = null;
  mapState.selected = null;
  mapState.selectedEdge = null;
  mapState.highlightName = null;
  $("name-id-input").value = "";
  $("inspector-body").hidden = true;
  $("empty-hint").hidden = false;
  globalPois = null;
  globalPoisRequested = false;
}

// ---------- header / open ----------
async function refreshState() {
  const s = await fetchJSON("/api/state");
  $("busy-spinner").hidden = !s.busy;
  $("message-bar").textContent = s.error || s.message;
  if (s.disc) {
    state.discPath = s.disc.path;
    $("metrics").hidden = false;
    $("workspace").hidden = false;
    $("brand-sub").textContent = s.disc.path;
    $("m-members").textContent = s.disc.memberCount;
    $("m-size").textContent = s.disc.sizePretty;
    $("m-md5").textContent = s.disc.verifiedMD5Count;
    $("m-integrity").textContent = "VALID";
  }
  return s;
}

async function onOpenClick() {
  $("open-btn").disabled = true;
  const path = $("iso-path").value.trim();
  const mapPath = $("map-path").value.trim();
  try {
    await fetchJSON("/api/open", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ path, mapPath }),
    });
    while (true) {
      const s = await refreshState();
      if (!s.busy) break;
      await sleep(400);
    }
    const s = await fetchJSON("/api/state");
    if (s.disc && !s.error) {
      resetDiscView();
      await loadGroupsAndItems();
      // Keeps the current file preselected next time this browser opens the app.
      try { localStorage.setItem("lastISOPath", path); } catch (e) { /* private mode etc. */ }
    }
  } catch (e) {
    $("message-bar").textContent = e.message;
  } finally {
    $("open-btn").disabled = false;
    $("busy-spinner").hidden = true;
  }
}

// ---------- sidebar ----------
async function loadGroupsAndItems() {
  const groups = await fetchJSON("/api/groups");
  const sel = $("group-select");
  sel.innerHTML = "";
  for (const [value, label] of [["All internal files", "All internal files"], ["ISO files", "ISO files / checksums"]]) {
    const o = document.createElement("option"); o.value = value; o.textContent = label; sel.appendChild(o);
  }
  for (const g of groups) { const o = document.createElement("option"); o.value = g; o.textContent = g; sel.appendChild(o); }
  sel.value = state.group;
  const items = await loadItems();
  if (items.length && !state.itemId) {
    const preferred = items.find(i => i.name === "ED722_CS0Y_1.xac") || items[0];
    await selectItem(preferred.id);
  }
}

async function loadItems() {
  const params = new URLSearchParams({ group: state.group, search: state.search });
  const items = await fetchJSON("/api/items?" + params.toString());
  $("item-count").textContent = items.length + " files";
  const list = $("item-list");
  list.innerHTML = "";
  const frag = document.createDocumentFragment();
  for (const it of items) {
    const row = document.createElement("div");
    row.className = "item-row" + (it.id === state.itemId ? " selected" : "");
    row.dataset.id = it.id;
    row.innerHTML = `<div class="name"><span class="seal">&#10003;</span><span>${escapeHtml(it.name)}</span></div>` +
      `<div class="sub"><span>${prettyBytes(it.size)}</span><span>${escapeHtml(it.kind.toUpperCase())}</span></div>`;
    row.onclick = () => selectItem(it.id);
    frag.appendChild(row);
  }
  list.appendChild(frag);
  return items;
}

// ---------- item selection ----------
async function selectItem(id) {
  state.itemId = id;
  const epoch = state.discEpoch;
  document.querySelectorAll(".item-row").forEach(r => r.classList.toggle("selected", r.dataset.id === id));
  $("empty-hint").hidden = true;
  $("inspector-body").hidden = false;
  const data = await fetchJSON(`/api/item/${encodeURIComponent(id)}`);
  if (!isCurrentItem(id, epoch)) return;
  state.currentItem = data.item;
  state.currentItemSize = data.item.size;
  state.pageOffset = 0;
  $("item-name").textContent = data.item.name;
  $("item-parent").textContent = data.item.parent || "ISO file";
  $("item-meta").textContent = `${data.sizePretty} · ISO ${data.offsetHex} · LBA ${data.lba}`;
  $("item-verify").textContent = `Source image passed ISO structure checks and all ${data.verifiedMD5Count} vendor MD5 checks.`;
  $("page-offset").value = "0";
  $("page-offset-2").value = "0";
  mapState.zoom = 1; mapState.pan = { x: 0, y: 0 }; mapState.pointer = null; mapState.selected = null; mapState.selectedEdge = null; mapState.highlightName = null;
  $("name-id-input").value = "";
  await loadTab(state.tab);
}

// ---------- tabs ----------
function setTab(name) {
  state.tab = name;
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab-panel").forEach(p => p.hidden = p.id !== "tab-" + name);
  loadTab(name);
}
async function loadTab(name) {
  if (!state.itemId) return;
  try {
    if (name === "map") await loadMapTab();
    else if (name === "names") await loadNamesTab();
    else if (name === "tiles") await loadTilesTab();
    else if (name === "structure") await loadStructureTab();
    else if (name === "bytes" || name === "strings") await loadPage(state.pageOffset);
    else if (name === "research") await loadResearchTab();
  } catch (e) {
    $("message-bar").textContent = e.message;
  }
}

// ---------- Names tab ----------
async function loadNamesTab() {
  const id = state.itemId, epoch = state.discEpoch;
  const data = await fetchJSON(`/api/item/${encodeURIComponent(id)}/names`);
  if (!isCurrentItem(id, epoch)) return;
  const body = $("names-body");
  body.innerHTML = "";
  if (!data.tables.length) {
    body.innerHTML = `<div class="hint">${escapeHtml(data.note || "No intact supported name tables in this file.")}</div>`;
    return;
  }
  for (const t of data.tables) {
    const div = document.createElement("div");
    div.className = "name-table";
    const h = document.createElement("h3");
    h.textContent = `${t.section} · ${t.declaredNames} declared names`;
    div.appendChild(h);
    const btn = document.createElement("button");
    btn.textContent = `Inspect compressed names (${t.encodedSize} bytes)`;
    btn.onclick = () => jumpToBytes(t.encodedOffset);
    div.appendChild(btn);
    for (const entry of t.entries) {
      const row = document.createElement("div");
      row.className = "name-entry";
      const off = document.createElement("button");
      off.className = "off mono";
      off.textContent = toHex(entry.offset);
      off.onclick = () => jumpToBytes(entry.offset);
      const label = document.createElement("span");
      label.className = "label";
      label.textContent = entry.label;
      const val = document.createElement("span");
      val.className = "mono";
      val.textContent = entry.value;
      row.append(off, label, val);
      div.appendChild(row);
    }
    body.appendChild(div);
  }
}

function jumpToBytes(offset) {
  state.pageOffset = offset;
  $("page-offset").value = String(offset);
  $("page-offset-2").value = String(offset);
  setTab("bytes");
}

// ---------- Tiles tab ----------
async function loadTilesTab() {
  const data = await fetchJSON(`/api/item/${encodeURIComponent(state.itemId)}/tile`);
  const body = $("tiles-body");
  body.innerHTML = "";
  if (!data.available) {
    body.innerHTML = `<div class="hint">${escapeHtml(data.note || "")}</div>`;
    return;
  }
  const summary = document.createElement("h3");
  summary.textContent = `${data.neighborTileCount} tile IDs · ${data.asymmetricCount} asymmetric neighbor entries`;
  body.appendChild(summary);
  const note = document.createElement("div");
  note.className = "hint";
  note.textContent = "Recorded neighbor lists describe database relationships. They do not establish traversable roads across tile boundaries. Damaged headers are omitted from the filename mapping.";
  body.appendChild(note);
  if (!data.selected) {
    const p = document.createElement("div");
    p.className = "hint"; p.style.marginTop = "10px";
    p.textContent = "Select a tile with an intact header to browse its neighbors.";
    body.appendChild(p);
    return;
  }
  const sel = document.createElement("div");
  sel.className = "mono"; sel.style.margin = "10px 0";
  sel.textContent = `Selected tile ID: ${data.selected.tileID}`;
  body.appendChild(sel);
  for (const nb of data.selected.neighbors) {
    const div = document.createElement("div");
    div.className = "tile-neighbor";
    const h = document.createElement("h4");
    h.textContent = `Neighbor ${nb.tileID}${nb.oneSided ? " · one-sided entry" : ""}`;
    div.appendChild(h);
    for (const name of nb.members) {
      const b = document.createElement("button");
      b.textContent = name;
      b.onclick = async () => {
        const r = await fetchJSON(`/api/member-id/${encodeURIComponent(name)}`);
        if (r.id) { setTab("map"); await selectItem(r.id); }
      };
      div.appendChild(b);
    }
    body.appendChild(div);
  }
}

// ---------- Structure tab ----------
async function loadStructureTab() {
  const data = await fetchJSON(`/api/item/${encodeURIComponent(state.itemId)}/structure`);
  $("structure-note").textContent = data.note || "";
  const body = $("structure-body");
  body.innerHTML = "";
  if (!data.sections.length) {
    body.innerHTML = '<div class="hint" style="padding:10px 0">No supported map-section framing found. Use Bytes or Strings to inspect this format.</div>';
  } else {
    for (const s of data.sections) {
      const row = document.createElement("div");
      row.className = "section-row" + (s.missing > 0 ? " missing" : "");
      row.innerHTML = `<div style="flex:1"><div class="name">${escapeHtml(s.name)}</div>` +
        `<div class="meta mono">${toHex(s.offset)} · version word ${s.versionWord}</div></div>` +
        `<div class="size">${prettyBytes(s.size)}</div>`;
      row.onclick = () => jumpToBytes(s.offset);
      body.appendChild(row);
    }
  }

  const partitions = await fetchJSON(`/api/item/${encodeURIComponent(state.itemId)}/vector-partitions`);
  const pdiv = document.createElement("div");
  pdiv.style.marginTop = "16px";
  if (partitions.available) {
    const p = partitions.partitions;
    pdiv.innerHTML = `<h3>Vector block partitions</h3>
      <p class="hint">XAC v9 header offsets partition the ${p.blockOffsets.length}-block VEKTORBLOCK region into
      four cutoff bands (plus two sub-bands). Routing/display meaning of the bands is not established --
      this is structural framing only.</p>
      <p class="mono">base ${toHex(p.base)} · span ${prettyBytes(p.span)}<br>
      cutoff ordinals: [${p.cutoffOrdinals.join(", ")}] of ${p.blockOffsets.length}<br>
      sub-cutoff ordinals: [${p.subcutoffOrdinals.join(", ")}]</p>`;
  } else {
    pdiv.innerHTML = `<h3>Vector block partitions</h3><p class="hint">${escapeHtml(partitions.note || "Not available for this file.")}</p>`;
  }
  body.appendChild(pdiv);
}

// ---------- Bytes / Strings tabs ----------
async function loadPage(offset) {
  const data = await fetchJSON(`/api/item/${encodeURIComponent(state.itemId)}/page?offset=${encodeURIComponent(offset)}`);
  state.pageOffset = data.offset;
  $("page-offset").value = String(data.offset);
  $("page-offset-2").value = String(data.offset);
  $("hex-view").textContent = data.hexText;
  const sb = $("strings-body");
  sb.innerHTML = "";
  if (!data.strings.length) {
    sb.innerHTML = '<div class="hint">No printable ASCII runs found.</div>';
  } else {
    for (const hit of data.strings) {
      const row = document.createElement("div");
      row.className = "string-hit";
      const off = document.createElement("button");
      off.className = "off mono";
      off.textContent = toHex(hit.offset);
      off.onclick = () => jumpToBytes(hit.offset);
      const txt = document.createElement("span");
      txt.className = "mono";
      txt.textContent = hit.text;
      row.append(off, txt);
      sb.appendChild(row);
    }
  }
}

// ---------- Research tab ----------
async function loadResearchTab() {
  const data = await fetchJSON(`/api/research?item=${encodeURIComponent(state.itemId)}`);
  const body = $("research-body");
  body.innerHTML = `
    <h3>What is decoded</h3><p>${escapeHtml(data.whatIsDecoded)}</p>
    <h3>Observed FLDB layout</h3><p class="mono">${escapeHtml(data.fldbLayout)}</p>
    <h3>Observed map-section layout</h3><p>${escapeHtml(data.sectionLayout)}</p>
    <h3>Next reverse-engineering milestones</h3><p>${escapeHtml(data.milestones)}</p>
    <h3>Map updates are not implemented</h3><p>${escapeHtml(data.mapUpdates)}</p>
    ${data.storedWord ? `<p class="mono">This member's unidentified directory word: ${data.storedWord}. Record at ISO ${data.directoryOffset}.</p>` : ""}
    <p class="hint">${escapeHtml(data.descriptor || "")}</p>
    <p class="hint">Map: ${escapeHtml(data.mapPath || "none")}<br>Map timestamp: ${escapeHtml(data.mapStamp || "")}</p>`;

  const costDiv = document.createElement("div");
  try {
    const costs = await fetchJSON("/api/cost-tables");
    if (costs.available) {
      const t = costs.tables;
      const preview = t.primaryValues.slice(0, 16).join(", ");
      costDiv.innerHTML = `
        <h3>ETA-KOSTEN routing-cost table (raw)</h3>
        <p>512 primary values + 8 auxiliary values, read once per ISO from <span class="mono">ED722.xah</span>.
        Index meanings, numeric units and routing behavior are unresolved -- this is raw structural storage,
        not a confirmed cost/routing model. Each link's <span class="mono">costPrimaryIndex</span>
        (Map tab hover) comes from an empirical formula over its shared attribute word's bits
        10-12/0-2/5-7; that formula's real meaning is also unconfirmed.</p>
        <p class="mono">reserved word: ${t.reservedWord}<br>
        auxiliary values: [${t.auxiliaryValues.join(", ")}]<br>
        primary values (first 16 of 512): [${preview}, &hellip;]</p>`;
    } else {
      costDiv.innerHTML = `<h3>ETA-KOSTEN routing-cost table (raw)</h3><p class="hint">${escapeHtml(costs.note || "Not available.")}</p>`;
    }
  } catch (e) {
    costDiv.innerHTML = `<h3>ETA-KOSTEN routing-cost table (raw)</h3><p class="hint">${escapeHtml(e.message)}</p>`;
  }
  body.appendChild(costDiv);
}

// ---------- GDB (map-display database) overlay ----------
// Polygons (areas), polylines (roads as drawn on the head unit's map screen)
// and labelled points from ED722_15_v32a.gdb, in the same native coordinates
// as the XAC geometry (see ntg1/gdb.py, docs/GDB-LIT.md).
// Area classes as observed around Monaco (not confirmed from the firmware):
// 0x10 sea/water, 0x12 park, 0x14 industrial zone, 0x1b hospital, 0x1c cemetery, 0x1f country land.
const GDB_AREA_COLORS = {
  0x10: "rgba(60,120,220,0.30)", 0x11: "rgba(80,150,200,0.18)", 0x12: "rgba(80,190,100,0.25)",
  0x13: "rgba(150,170,120,0.18)", 0x14: "rgba(190,140,190,0.22)", 0x1b: "rgba(230,90,90,0.25)",
  0x1c: "rgba(140,160,140,0.25)", 0x1f: "rgba(255,255,255,0.03)",
};
// Road category = attribute low byte (observed): 0 motorway, 1-3 main roads, 4/6 local, 7 lanes.
const GDB_LINE_COLORS = ["#e84bff", "#ff5a36", "#ff9c33", "#ffd23f", "#f5f08a", "#d9d9d9", "#b8b8b8", "#8c8c8c", "#707070"];
function gdbBox(main) {
  if (main.tileBounds) return main.tileBounds;
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const p of main.points) {
    minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
  }
  return { minX, minY, maxX, maxY };
}
function ensureGdb(cache, main) {
  const layer = $("gdb-layer").value;
  cache.gdb = cache.gdb || {};
  if (cache.gdb[layer]) return cache.gdb[layer];
  const b = gdbBox(main);
  const entry = { status: "loading", features: [] };
  cache.gdb[layer] = entry;
  $("gdb-note").textContent = "Loading GDB layer " + layer + "…";
  const q = `minX=${b.minX}&minY=${b.minY}&maxX=${b.maxX}&maxY=${b.maxY}&layer=${layer}`;
  fetchJSON(`/api/gdb/features?${q}`).then(r => {
    entry.status = "loaded"; entry.features = r.features;
    const n = { polygon: 0, polyline: 0, point: 0 };
    for (const f of r.features) n[f.form] = (n[f.form] || 0) + 1;
    $("gdb-note").textContent = `GDB layer ${layer}: ${n.polygon} polygons · ${n.polyline} polylines · ${n.point} points`;
    if (state.tab === "map") drawMap();
  }).catch(e => { entry.status = "failed"; $("gdb-note").textContent = "GDB: " + e.message; });
  return entry;
}
function drawGdbLayer(ctx, view, cache, main) {
  if (!$("chk-gdb").checked) { $("gdb-note").textContent = ""; return; }
  const entry = ensureGdb(cache, main);
  if (entry.status !== "loaded") return;
  const proj = p => view.project({ x: p[0], y: p[1] });
  for (const f of entry.features) {
    if (f.form !== "polygon" || f.points.length < 3) continue;
    ctx.beginPath();
    f.points.forEach((p, i) => { const q = proj(p); if (i) ctx.lineTo(q.x, q.y); else ctx.moveTo(q.x, q.y); });
    ctx.closePath();
    ctx.fillStyle = GDB_AREA_COLORS[f.attribute & 0xff] || "rgba(160,160,160,0.12)";
    ctx.fill();
  }
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  for (const f of entry.features) {
    if (f.form !== "polyline") continue;
    const cat = f.attribute & 0xff;
    ctx.strokeStyle = GDB_LINE_COLORS[Math.min(cat, GDB_LINE_COLORS.length - 1)];
    ctx.globalAlpha = 0.75;
    ctx.lineWidth = cat <= 3 ? 3.2 : 1.8;
    ctx.beginPath();
    f.points.forEach((p, i) => { const q = proj(p); if (i) ctx.lineTo(q.x, q.y); else ctx.moveTo(q.x, q.y); });
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
  ctx.font = "10px sans-serif";
  const placed = [];   // label boxes already drawn; a label that would overlap one is skipped
  for (const f of entry.features) {
    if (f.form !== "point") continue;
    const q = proj(f.points[0]);
    ctx.fillStyle = "#7dff8a";
    ctx.beginPath(); ctx.arc(q.x, q.y, 2, 0, Math.PI * 2); ctx.fill();
    if (!f.name || mapState.zoom < 2) continue;
    const m = ctx.measureText(f.name);
    const w = (m && m.width) || f.name.length * 6;
    const box = { x: q.x + 4, y: q.y - 13, w, h: 12 };
    if (placed.some(b => box.x < b.x + b.w && b.x < box.x + box.w && box.y < b.y + b.h && b.y < box.y + box.h)) continue;
    placed.push(box);
    ctx.lineWidth = 3;
    ctx.strokeStyle = "rgba(0,0,0,0.7)";
    ctx.strokeText(f.name, q.x + 4, q.y - 3);
    ctx.fillStyle = "rgba(220,255,225,0.95)";
    ctx.fillText(f.name, q.x + 4, q.y - 3);
  }
}

// ---------- Map tab ----------
async function loadMapTab() {
  const id = state.itemId;
  const epoch = state.discEpoch;
  if (!mapCache[id]) mapCache[id] = { main: null, neighborNames: null, neighborNote: "", neighbors: {} };
  const cache = mapCache[id];
  if (!cache.main) {
    $("map-busy-panel").hidden = false;
    $("map-busy-panel").textContent = "Decoding vector blocks…";
    cache.main = await fetchJSON(`/api/item/${encodeURIComponent(id)}/geometry`);
    if (!isCurrentItem(id, epoch)) return;
    $("map-busy-panel").hidden = true;
  }
  renderMapSummary(cache.main);
  drawMap();
  ensureGlobalPois();
  if (cache.neighborNames === null) {
    const nn = await fetchJSON(`/api/item/${encodeURIComponent(id)}/neighbor-names`);
    if (!isCurrentItem(id, epoch)) return;
    cache.neighborNames = nn.names;
    cache.neighborNote = nn.note;
    renderNeighborNote(cache);
  }
  if (cache.neighborNames.length) {
    $("map-busy-panel").textContent = "Loading neighboring tiles…";
    $("map-busy-panel").hidden = false;
    for (const name of cache.neighborNames) {
      if (!isCurrentItem(id, epoch)) return;
      if (!cache.neighbors[name]) {
        try {
          cache.neighbors[name] = await fetchJSON(`/api/geometry-by-name/${encodeURIComponent(name)}`);
          if (!isCurrentItem(id, epoch)) return;
        } catch (e) {
          if (!isCurrentItem(id, epoch)) return;
          cache.neighborNote += (cache.neighborNote ? "\n" : "") + `${name}: ${e.message}`;
          renderNeighborNote(cache);
        }
      }
      if (!isCurrentItem(id, epoch)) return;
      drawMap();
    }
    $("map-busy-panel").hidden = true;
  }
}

function renderNeighborNote(cache) {
  $("neighbor-note-wrap").hidden = !cache.neighborNote;
  $("neighbor-note").textContent = cache.neighborNote;
}

function renderMapSummary(main) {
  $("map-summary").textContent = `${main.points.length} nodes · ${main.edges.length} links`;
  const supports = mapSupportsOSM(main);
  $("chk-osm").disabled = !supports;
  $("osm-note").textContent = supports ? "ED722 geographic alignment · straight decoded links" : "Automatic alignment unavailable for this dataset";
  $("name-highlight-row").hidden = !main.nameAssociations;
  if (main.nameAssociations) $("name-assoc-count").textContent = `${main.nameAssociations.links.length} name/link associations`;
  $("map-stats").textContent = `${main.matchedLinks} / ${main.declaredLinks} declared links matched · ${main.crossBlockLinks} visible links across blocks · ${main.linksWithoutCoordinates} links lack coordinates`;
  const houseLinks = main.houseNumbers ? Object.keys(main.houseNumbers).length : 0;
  const houses = houseLinks
    ? ` · house numbers on ${houseLinks} links (${main.houseNumberEntries} address entries)` : "";
  $("map-stats2").textContent = `${main.decodedBlocks} decoded blocks · ${main.skippedBlocks} omitted blocks · ${main.skippedNodes} omitted nodes${houses}`;
  $("map-notes-wrap").hidden = main.notes.length === 0;
  $("map-notes").textContent = main.notes.join("\n");
  $("export-geometry-btn").hidden = main.points.length === 0;
}

function buildVisibleLayers(cache) {
  const main = cache.main;
  const level = $("neighbor-level").value;
  const supports = mapSupportsOSM(main);
  const layers = [{ name: main.name, map: main, isMain: true }];
  if (level !== "hidden") {
    for (const name of cache.neighborNames || []) {
      const nm = cache.neighbors[name];
      if (!nm) continue;
      const sparse = name.endsWith("_2.xac");
      if ((level === "sparse") !== sparse) continue;
      if (supports && nm.coordinateSystem !== main.coordinateSystem) continue;
      layers.push({ name, map: nm, isMain: false });
    }
  }
  return layers;
}

function computeViewport(main, size) {
  const geographic = mapSupportsOSM(main);
  const xs = main.points.map(p => p.x), ys = main.points.map(p => p.y);
  const minX = xs.length ? Math.min(...xs) : 0, maxX = xs.length ? Math.max(...xs) : 1;
  const minY = ys.length ? Math.min(...ys) : 0, maxY = ys.length ? Math.max(...ys) : 1;
  const toWorld = (x, y) => geographic ? ed722World(x, y) : { x, y };
  const low = toWorld(minX, minY), high = toWorld(maxX, maxY);
  const center = { x: (low.x + high.x) / 2, y: (low.y + high.y) / 2 };
  const minimumSpan = geographic ? 1e-8 : 1;
  const scale = Math.min(Math.max(1, size.w - 48) / Math.max(minimumSpan, high.x - low.x),
    Math.max(1, size.h - 48) / Math.max(minimumSpan, high.y - low.y)) * mapState.zoom;
  const offset = { x: mapState.pan.x, y: mapState.pan.y };
  return {
    size, center, scale, offset, geographic,
    screen(wx, wy) { return { x: size.w / 2 + (wx - center.x) * scale + offset.x, y: size.h / 2 - (wy - center.y) * scale + offset.y }; },
    project(p) { const w = toWorld(p.x, p.y); return this.screen(w.x, w.y); },
    worldFromScreen(sx, sy) { return { x: (sx - size.w / 2 - offset.x) / scale + center.x, y: -(sy - size.h / 2 - offset.y) / scale + center.y }; },
    nativeFromScreen(sx, sy) { const w = this.worldFromScreen(sx, sy); return geographic ? ed722NativeFromWorld(w.x, w.y) : w; },
  };
}

function osmTilesForViewport(view) {
  if (!view.geographic) return [];
  const z = Math.min(19, Math.max(0, Math.round(Math.log2(view.scale / 256))));
  const n = 1 << z;
  const left = view.worldFromScreen(0, 0), right = view.worldFromScreen(view.size.w, view.size.h);
  const firstX = Math.max(0, Math.floor(left.x * n)), lastX = Math.min(n - 1, Math.floor(right.x * n));
  const firstY = Math.max(0, Math.floor((1 - left.y) * n)), lastY = Math.min(n - 1, Math.floor((1 - right.y) * n));
  if (firstX > lastX || firstY > lastY || (lastX - firstX + 1) * (lastY - firstY + 1) > 256) return [];
  const tiles = [];
  for (let y = firstY; y <= lastY; y++) for (let x = firstX; x <= lastX; x++) tiles.push({ z, x, y });
  return tiles;
}
function osmRect(view, tile) {
  const n = 1 << tile.z;
  const a = view.screen(tile.x / n, 1 - tile.y / n);
  const b = view.screen((tile.x + 1) / n, 1 - (tile.y + 1) / n);
  return { x: a.x, y: a.y, w: b.x - a.x, h: b.y - a.y };
}
let osmFailures = 0;
function loadOsmTiles(tiles) {
  for (const t of tiles) {
    const key = `${t.z}/${t.x}/${t.y}`;
    if (osmCache.has(key)) continue;
    osmCache.set(key, { status: "loading" });
    const img = new Image();
    img.onload = () => { osmCache.set(key, { status: "loaded", img }); if (state.tab === "map") drawMap(); };
    img.onerror = () => { osmCache.set(key, { status: "failed" }); osmFailures++; if (state.tab === "map") drawMap(); };
    img.src = `https://tile.openstreetmap.org/${t.z}/${t.x}/${t.y}.png`;
  }
}

function nearestNode(visible, view, pointer) {
  let best = 64, found = null;
  for (const layer of visible) {
    const pts = layer.map.points;
    for (let i = 0; i < pts.length; i++) {
      const xy = view.project(pts[i]);
      const dx = xy.x - pointer.x, dy = xy.y - pointer.y;
      const d = dx * dx + dy * dy;
      if (d < best) { best = d; found = { name: layer.name, index: i }; }
    }
  }
  return found;
}
function distToSegmentSq(p, a, b) {
  const dx = b.x - a.x, dy = b.y - a.y;
  const lenSq = dx * dx + dy * dy;
  if (lenSq === 0) return (p.x - a.x) ** 2 + (p.y - a.y) ** 2;
  let t = ((p.x - a.x) * dx + (p.y - a.y) * dy) / lenSq;
  t = Math.max(0, Math.min(1, t));
  const px = a.x + t * dx, py = a.y + t * dy;
  return (p.x - px) ** 2 + (p.y - py) ** 2;
}
function nearestEdge(visible, view, pointer) {
  let best = 49, found = null; // within ~7px
  for (const layer of visible) {
    const pts = layer.map.points, edges = layer.map.edges;
    for (let i = 0; i < edges.length; i++) {
      const e = edges[i];
      const a = view.project(pts[e.from]), b = view.project(pts[e.to]);
      const d = distToSegmentSq(pointer, a, b);
      if (d < best) { best = d; found = { name: layer.name, index: i, edge: e }; }
    }
  }
  return found;
}
// POIs from the main tile's LOCAL POIS section (see ntg/pois.py). Only drawn
// and hit-tested when the "POIs" toggle is on.
// Country-level POIs (motorway exits/services, border crossings, airports) from the
// ED722_<n>.poi GLOBAL POIS files. Loaded once per opened ISO, drawn when in view.
let globalPois = null;
let globalPoisRequested = false;
async function ensureGlobalPois() {
  if (globalPoisRequested) return;
  const epoch = state.discEpoch;
  globalPoisRequested = true;
  try {
    const r = await fetchJSON("/api/global-pois");
    if (state.discEpoch !== epoch) return;
    globalPois = r.available ? r.pois : [];
  } catch (e) {
    if (state.discEpoch !== epoch) return;
    globalPois = [];
  }
  if (state.tab === "map") drawMap();
}
function visiblePoiLists(main) {
  const lists = [];
  if ($("chk-pois").checked && main.pois) lists.push(main.pois);
  if ($("chk-global-pois").checked && globalPois) lists.push(globalPois);
  return lists;
}
function nearestPoi(main, view, pointer) {
  let best = 64, found = null; // within 8px
  for (const list of visiblePoiLists(main)) {
    for (const poi of list) {
      const xy = view.project(poi);
      const d = (xy.x - pointer.x) ** 2 + (xy.y - pointer.y) ** 2;
      if (d < best) { best = d; found = poi; }
    }
  }
  return found;
}
function describePoi(poi) {
  const f = poi.fields;
  const lines = [];
  const street = [f.street, f.houseNumber].filter(Boolean).join(" ");
  if (street) lines.push(street);
  const place = [f.postcode, f.city].filter(Boolean).join(" ");
  if (place) lines.push(place);
  if (f.phone) lines.push("Tel. " + f.phone);
  if (f.brand) lines.push("Brand: " + f.brand);
  const sub = poi.subcategory;
  if (sub && sub.name) lines.push(sub.name + (sub.inferred ? " (inferred)" : ""));
  else if (f.extra) lines.push("Extra: " + f.extra);
  const cat = poi.categoryName ? `${poi.categoryName} (${poi.category})` : `category ${poi.category}`;
  const meta = [poi.source ? `global POI #${poi.poiID} (${poi.source})` : `POI #${poi.poiID}`, cat];
  if (poi.linkRecordOffset != null) meta.push(`linked road ${toHex(poi.linkRecordOffset)}`);
  return { name: poi.name, lines, meta: meta.join(" · ") };
}
function updatePoiTooltip(poi, view) {
  const el = $("poi-tooltip");
  if (!poi) { el.hidden = true; return; }
  const d = describePoi(poi);
  el.innerHTML = `<div class="poi-name">${escapeHtml(d.name)}</div>` +
    d.lines.map(l => `<div>${escapeHtml(l)}</div>`).join("") +
    `<div class="poi-meta">${escapeHtml(d.meta)}</div>`;
  el.hidden = false;
  const xy = view.project(poi);
  const wrap = $("map-canvas-wrap").getBoundingClientRect();
  const w = el.offsetWidth, h = el.offsetHeight;
  el.style.left = Math.max(4, Math.min(wrap.width - w - 4, xy.x + 12)) + "px";
  el.style.top = Math.max(4, Math.min(wrap.height - h - 4, xy.y - h - 10)) + "px";
}
function findMapByName(cache, name) {
  if (cache.main && cache.main.name === name) return cache.main;
  if (cache.neighbors[name]) return cache.neighbors[name];
  return null;
}
function formatStreetNames(streetNames) {
  if (!streetNames || !streetNames.length) return "";
  const parts = streetNames.map(sn => {
    if (!sn.text) return `#${sn.nameID} (undecoded)`;
    return sn.reliable ? `"${sn.text}"` : `starts "${sn.text}"? (unreliable guess)`;
  });
  return " · " + parts.join(" / ");
}
// NAVSTREETS SPEED_CAT domain, values 1-8 (index 0 unused -- our bit-derived
// speedCategory is 0-7, one below the real domain's 1-8). Confirmed against
// real NAVTEQ source data via github.com/geofabrik/morituri (comm2osm),
// plugins/navteq/navteq_mappings.hpp's speed_cat_metric[] table.
const SPEED_CAT_LABELS = ["", ">130 km/h", "101-130 km/h", "91-100 km/h", "71-90 km/h",
                           "51-70 km/h", "31-50 km/h", "11-30 km/h", "<11 km/h"];
// Compress a decoded house-number list back to "12-24 even" / "3, 7, 9" for display.
function formatHouseNumbers(nums) {
  if (!nums || !nums.length) return "";
  if (nums.length === 1) return String(nums[0]);
  const step = nums[1] - nums[0];
  const even = nums.every((n, i) => i === 0 || n - nums[i - 1] === step);
  if (even && (step === 1 || step === -1)) return `${nums[0]}-${nums[nums.length - 1]}`;
  if (even && (step === 2 || step === -2)) {
    return `${nums[0]}-${nums[nums.length - 1]} ${nums[0] % 2 ? "odd" : "even"}`;
  }
  return nums.join(", ");
}
function describeHouseNumbers(map, edge) {
  const rows = map && map.houseNumbers && map.houseNumbers[edge.recordOffset];
  if (!rows || !rows.length) return "";
  const left = [], right = [];
  rows.forEach(r => { (r.left || []).forEach(n => left.push(n)); (r.right || []).forEach(n => right.push(n)); });
  const uniq = a => Array.from(new Set(a)).sort((x, y) => x - y);
  // The flag byte's low nibble is the left side of the link in its stored
  // from->to direction, the high nibble the right side -- checked against OSM
  // address positions in Cologne and Belgrade. See docs/HOUSE-NUMBERS.md.
  const parts = [];
  if (left.length) parts.push("left " + formatHouseNumbers(uniq(left)));
  if (right.length) parts.push("right " + formatHouseNumbers(uniq(right)));
  return parts.length ? ` · house numbers: ${parts.join(", ")}` : "";
}
function describeEdge(name, edge, isMain, map) {
  const ids = edge.nameIDs && edge.nameIDs.length ? edge.nameIDs.join(", ") : "none";
  const label = edge.nameIDs && edge.nameIDs.length > 1 ? "name IDs" : "name ID";
  const names = formatStreetNames(edge.streetNames);
  const tier = edge.roadTier != null ? ` · road tier ${edge.roadTier}/3 (exp.)` : "";
  const speed = edge.speedCategory != null
    ? ` · speed cat. ${edge.speedCategory + 1}/8 "${SPEED_CAT_LABELS[edge.speedCategory + 1]}" (exp.)` : "";
  const lanes = edge.laneHint ? ` · ${edge.laneHint}` : "";
  const b16 = edge.bit16 != null
    ? (edge.bit16 ? " · potential two-way (unconfirmed, weak signal)" : " · potential one-way (unconfirmed)")
    : "";
  const dirHint = edge.dirTravelHint ? ` · direction: ${edge.dirTravelHint}` : "";
  const md = edge.multiplyDigitisedHint ? " · potential Multiply Digitised (unconfirmed)" : "";
  const cost = edge.costPrimaryValue != null
    ? ` · cost table[${edge.costPrimaryIndex}]=${edge.costPrimaryValue} (raw, unconfirmed)` : "";
  const refs = edge.attributeDecoding && edge.attributeDecoding.localReferences
    ? ` · ${edge.attributeDecoding.localReferences.length} local link ref${edge.attributeDecoding.localReferences.length === 1 ? "" : "s"} (exp.)`
    : "";
  const houses = describeHouseNumbers(map, edge);
  return `${name}${isMain ? " · main" : " · neighbor"} link · ${label}: ${ids}${names}${houses}${tier}${speed}${lanes}${b16}${dirHint}${md}${cost}${refs}${edge.crossBlock ? " · cross-block" : ""}`;
}
function updateLinkInfo(cache, visible, hoverEdge, hit) {
  const el = $("link-info");
  if (hit) {
    const layer = visible.find(v => v.name === hit.name);
    const p = layer && layer.map.points[hit.index];
    if (p && p.gradeHint) {
      el.textContent = `Node (${layer.isMain ? "main" : "neighbor"}) · possible ${p.gradeHint} structure (exp., e.g. bridge/tunnel)`;
      return;
    }
  }
  if (hoverEdge) {
    const layer = visible.find(v => v.name === hoverEdge.name);
    el.textContent = "Hovering " + describeEdge(hoverEdge.name, hoverEdge.edge,
      !!(layer && layer.isMain), layer && layer.map);
    return;
  }
  if (mapState.selectedEdge) {
    const m = findMapByName(cache, mapState.selectedEdge.name);
    const edge = m && m.edges[mapState.selectedEdge.index];
    if (edge) {
      el.textContent = "Selected " + describeEdge(mapState.selectedEdge.name, edge,
        cache.main.name === mapState.selectedEdge.name, m);
      return;
    }
  }
  el.textContent = "Click a line to see its name ID(s); hover to preview.";
}
function tilesAtPointer(visible, view, pointer) {
  if (!pointer) return [];
  const p = view.nativeFromScreen(pointer.x, pointer.y);
  return visible.filter(v => v.map.tileBounds &&
    p.x >= v.map.tileBounds.minX && p.x <= v.map.tileBounds.maxX &&
    p.y >= v.map.tileBounds.minY && p.y <= v.map.tileBounds.maxY);
}

function drawMap() {
  const wrap = $("map-canvas-wrap");
  const canvas = $("map-canvas");
  const rect = wrap.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, rect.width * dpr);
  canvas.height = Math.max(1, rect.height * dpr);
  canvas.style.width = rect.width + "px";
  canvas.style.height = rect.height + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const size = { w: rect.width, h: rect.height };
  ctx.fillStyle = "#06141c";
  ctx.fillRect(0, 0, size.w, size.h);

  const cache = mapCache[state.itemId];
  if (!cache || !cache.main) return;
  const main = cache.main;
  if (!main.points.length) {
    ctx.fillStyle = "#7f929c";
    ctx.font = "13px sans-serif";
    const lines = main.notes.length ? main.notes : ["No geometry to display."];
    lines.forEach((n, i) => ctx.fillText(n, 16, 24 + i * 18));
    updateOverlays(null, []);
    updatePoiTooltip(null);
    $("link-info").textContent = "Click a line to see its name ID(s); hover to preview.";
    return;
  }
  const view = computeViewport(main, size);
  const visible = buildVisibleLayers(cache);
  $("neighbor-count").textContent = `${visible.length - 1} direct tiles`;

  // Keep the original thin, low-key geometry when the background is off. Over
  // a detailed OSM tile, make the decoded roads stand out and grow their
  // screen width as the user inspects individual streets, without thinning
  // them below the overview width.
  const hasOSMBackground = showOSM && view.geographic;
  const roadWidthMultiplier = hasOSMBackground ? Math.min(3.5, Math.max(1, Math.pow(mapState.zoom, 0.55))) : 1;

  let requestedTiles = [];
  if (showOSM && view.geographic) {
    requestedTiles = osmTilesForViewport(view);
    loadOsmTiles(requestedTiles);
    for (const t of requestedTiles) {
      const entry = osmCache.get(`${t.z}/${t.x}/${t.y}`);
      if (entry && entry.status === "loaded") {
        const r = osmRect(view, t);
        ctx.drawImage(entry.img, r.x, r.y, r.w, r.h);
      }
    }
    ctx.fillStyle = "rgba(0,0,0,0.28)";
    ctx.fillRect(0, 0, size.w, size.h);
  }

  ctx.strokeStyle = "rgba(255,255,255,0.045)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let x = 0; x < size.w; x += 64) { ctx.moveTo(x, 0); ctx.lineTo(x, size.h); }
  for (let y = 0; y < size.h; y += 64) { ctx.moveTo(0, y); ctx.lineTo(size.w, y); }
  ctx.stroke();

  drawGdbLayer(ctx, view, cache, main);

  const showCross = $("chk-cross").checked;
  const showNodes = $("chk-nodes").checked;
  const level = $("neighbor-level").value;

  if (level !== "hidden") {
    ctx.strokeStyle = hasOSMBackground ? "rgba(176,123,240,0.25)" : "rgba(176,123,240,0.65)";
    ctx.lineWidth = hasOSMBackground ? 0.94 * roadWidthMultiplier : 1;
    ctx.beginPath();
    for (const layer of visible.slice(1)) {
      for (const e of layer.map.edges) {
        if (e.crossBlock && !showCross) continue;
        const a = view.project(layer.map.points[e.from]), b = view.project(layer.map.points[e.to]);
        ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
      }
    }
    ctx.stroke();
  }

  ctx.lineCap = "round"; ctx.lineJoin = "round";
  const showTiers = $("chk-tiers").checked;
  const TIER_STYLE = {
    0: { width: 0.7, alpha: 0.45 },
    1: { width: 1.1, alpha: 0.65 },
    2: { width: 1.7, alpha: 0.85 },
    3: { width: 2.4, alpha: 1.0 },
  };
  const tierOrder = showTiers ? [null, 0, 1, 2, 3] : [null];
  if (hasOSMBackground) {
    // A narrow dark casing keeps bright roads legible over pale and
    // saturated map features without changing the no-background view.
    ctx.strokeStyle = "rgba(0,0,0,0.17)";
    ctx.beginPath();
    for (const tier of tierOrder) {
      const style = tier == null ? { width: 1.2 } : TIER_STYLE[tier];
      ctx.lineWidth = style.width * roadWidthMultiplier + 1.5;
      for (const e of main.edges) {
        if (e.crossBlock && !showCross) continue;
        if (showTiers && (e.roadTier ?? null) !== tier) continue;
        const a = view.project(main.points[e.from]), b = view.project(main.points[e.to]);
        ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
      }
    }
    ctx.stroke();
  }
  for (const tier of tierOrder) {
    const style = tier == null ? { width: 1.2, alpha: 0.85 } : TIER_STYLE[tier];
    // Brighter, more saturated cyan specifically over OSM, at low alpha since
    // the dark casing pass above already carries the contrast; unchanged
    // muted cyan when there's no background to compete with.
    ctx.strokeStyle = hasOSMBackground ? "rgba(0,242,255,0.25)" : `rgba(70,200,224,${style.alpha})`;
    ctx.lineWidth = style.width * roadWidthMultiplier;
    ctx.beginPath();
    for (const e of main.edges) {
      if (e.crossBlock && !showCross) continue;
      if (showTiers && (e.roadTier ?? null) !== tier) continue;
      const a = view.project(main.points[e.from]), b = view.project(main.points[e.to]);
      ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
    }
    ctx.stroke();
  }

  const highlight = mapState.highlightName;
  const yellowSegs = [];
  ctx.strokeStyle = hasOSMBackground ? "rgba(224,162,77,0.25)" : "rgba(224,162,77,0.8)";
  ctx.lineWidth = 1.4 * (hasOSMBackground ? roadWidthMultiplier : 1);
  ctx.beginPath();
  for (const e of main.edges) {
    if (e.crossBlock && showCross) {
      const a = view.project(main.points[e.from]), b = view.project(main.points[e.to]);
      ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
    }
    if (highlight != null && e.nameIDs.includes(highlight)) yellowSegs.push(e);
  }
  ctx.stroke();
  if (yellowSegs.length) {
    ctx.strokeStyle = "#e8d24d";
    ctx.lineWidth = 3;
    ctx.beginPath();
    for (const e of yellowSegs) {
      const a = view.project(main.points[e.from]), b = view.project(main.points[e.to]);
      ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
    }
    ctx.stroke();
  }

  if ($("chk-bit16").checked) {
    ctx.strokeStyle = "#ff4dd8";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    for (const e of main.edges) {
      if (e.crossBlock && !showCross) continue;
      if (e.bit16 !== false) continue; // bit16===false is the stronger, more consistent "potential one-way" direction
      const a = view.project(main.points[e.from]), b = view.project(main.points[e.to]);
      ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
    }
    ctx.stroke();
  }

  if ($("chk-multiplydig").checked) {
    ctx.strokeStyle = "#2dd4bf";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    for (const e of main.edges) {
      if (e.crossBlock && !showCross) continue;
      if (!e.multiplyDigitisedHint) continue;
      const a = view.project(main.points[e.from]), b = view.project(main.points[e.to]);
      ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
    }
    ctx.stroke();
  }

  if (showNodes || main.edges.length === 0) {
    ctx.fillStyle = "rgba(255,255,255,0.8)";
    for (const p of main.points) {
      const xy = view.project(p);
      ctx.beginPath(); ctx.arc(xy.x, xy.y, 1.5, 0, Math.PI * 2); ctx.fill();
    }
  }

  // Experimental grade-separation hints (see ntg/geometry.py MapPoint.gradeHint).
  for (const p of main.points) {
    if (!p.gradeHint) continue;
    const xy = view.project(p);
    ctx.fillStyle = p.gradeHint === "elevated" ? "#ffb020" : "#4da6ff";
    ctx.beginPath(); ctx.arc(xy.x, xy.y, 3, 0, Math.PI * 2); ctx.fill();
  }

  const hoverPoi = mapState.pointer ? nearestPoi(main, view, mapState.pointer) : null;
  const linked = hoverPoi && hoverPoi.linkRecordOffset != null
    ? main.edges.find(e => e.recordOffset === hoverPoi.linkRecordOffset) : null;
  if (linked) {
    const a = view.project(main.points[linked.from]), b = view.project(main.points[linked.to]);
    ctx.strokeStyle = "#ff7a45";
    ctx.lineWidth = 4; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
  }
  ctx.strokeStyle = "rgba(0,0,0,0.7)";
  ctx.lineWidth = 1;
  for (const list of visiblePoiLists(main)) {
    const global = list === globalPois;
    for (const poi of list) {
      const xy = view.project(poi);
      if (xy.x < -8 || xy.y < -8 || xy.x > size.w + 8 || xy.y > size.h + 8) continue;
      const hovered = poi === hoverPoi;
      ctx.fillStyle = hovered ? (global ? "#ffc4e0" : "#ffd0b8") : (global ? "#ff4fa3" : "#ff7a45");
      ctx.beginPath();
      if (global) {
        const r = hovered ? 7 : 4.5; // diamond, so global POIs stand apart from local dots
        ctx.moveTo(xy.x, xy.y - r); ctx.lineTo(xy.x + r, xy.y); ctx.lineTo(xy.x, xy.y + r); ctx.lineTo(xy.x - r, xy.y);
        ctx.closePath();
      } else {
        ctx.arc(xy.x, xy.y, hovered ? 6 : 3.5, 0, Math.PI * 2);
      }
      ctx.fill(); ctx.stroke();
    }
  }

  const hit = (mapState.pointer && !hoverPoi) ? nearestNode(visible, view, mapState.pointer) : null;
  const hoverEdge = (mapState.pointer && !hit && !hoverPoi) ? nearestEdge(visible, view, mapState.pointer) : null;

  if (hoverEdge) {
    const layer = visible.find(v => v.name === hoverEdge.name);
    const a = view.project(layer.map.points[hoverEdge.edge.from]), b = view.project(layer.map.points[hoverEdge.edge.to]);
    ctx.strokeStyle = "rgba(255,255,255,0.9)";
    ctx.lineWidth = 4; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
  }
  if (mapState.selectedEdge) {
    const m = findMapByName(cache, mapState.selectedEdge.name);
    const edge = m && m.edges[mapState.selectedEdge.index];
    if (edge && m.points[edge.from] && m.points[edge.to]) {
      const a = view.project(m.points[edge.from]), b = view.project(m.points[edge.to]);
      ctx.strokeStyle = "#57c96a";
      ctx.lineWidth = 3.5; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      // Experimental: decoded local link references from this edge to nearby
      // descriptors. Drawn edge-midpoint to edge-midpoint; not a routing path.
      const refs = edge.attributeDecoding && edge.attributeDecoding.localReferences;
      if (refs && refs.length) {
        const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        ctx.strokeStyle = "rgba(230,100,220,0.85)";
        ctx.lineWidth = 1.3; ctx.setLineDash([4, 3]);
        ctx.beginPath();
        for (const ref of refs) {
          if (ref.resolvedTargetByteOffset == null) continue;
          const target = m.edges.find(e => e.recordOffset === ref.resolvedTargetByteOffset);
          if (!target || !m.points[target.from] || !m.points[target.to]) continue;
          const ta = view.project(m.points[target.from]), tb = view.project(m.points[target.to]);
          const tmid = { x: (ta.x + tb.x) / 2, y: (ta.y + tb.y) / 2 };
          ctx.moveTo(mid.x, mid.y); ctx.lineTo(tmid.x, tmid.y);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }
  }

  if (hit) {
    const layer = visible.find(v => v.name === hit.name);
    const xy = view.project(layer.map.points[hit.index]);
    ctx.fillStyle = "rgba(255,255,255,0.18)";
    ctx.beginPath(); ctx.arc(xy.x, xy.y, 8, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(xy.x, xy.y, 5, 0, Math.PI * 2); ctx.stroke();
  }
  if (mapState.selected) {
    const layer = visible.find(v => v.name === mapState.selected.name);
    if (layer && layer.map.points[mapState.selected.index]) {
      const xy = view.project(layer.map.points[mapState.selected.index]);
      ctx.fillStyle = "#e8d24d";
      ctx.beginPath(); ctx.arc(xy.x, xy.y, 4, 0, Math.PI * 2); ctx.fill();
    }
  }
  drawRoute(ctx, view);
  drawPlans(ctx, view);
  updateOverlays(view, visible);
  updateLinkInfo(cache, visible, hoverEdge, hit);
  updatePoiTooltip(hoverPoi, view);
}

// A route of the simulated navigation software (ntg1/route_links.py, /api/route): its line in
// native coordinates, drawn over whatever tile is open.
let routeOverlay = null;

async function loadRoute() {
  const path = $("route-path").value.trim();
  if (!path) { routeOverlay = null; $("route-note").textContent = ""; drawMap(); return; }
  $("route-note").textContent = "Reading the route…";
  try {
    const r = await fetchJSON(`/api/route?path=${encodeURIComponent(path)}`);
    routeOverlay = r;
    $("route-note").textContent = routeNote(r);
  } catch (e) {
    routeOverlay = null;
    $("route-note").textContent = "Route: " + e.message;
  }
  drawMap();
}

function routeNote(r) {
  const km = m => (m / 1000).toFixed(1) + " km";
  const found = r.resolved === r.links && r.chain ? "" : ` · ${r.resolved} of ${r.links} links found${r.chain ? "" : ", not one chain"}`;
  return `${r.name}: ${km(r.softwareMetres)} · ${r.links} links${found} · tiles ${r.tiles.join(" ")}`;
}

function drawRoute(ctx, view) {
  if (!routeOverlay) return;
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  for (const [color, width] of [["rgba(255,255,255,0.9)", 6], ["#1f6fff", 3.5]]) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    for (const piece of routeOverlay.pieces) {
      piece.forEach((p, i) => { const q = view.project({ x: p[0], y: p[1] }); if (i) ctx.lineTo(q.x, q.y); else ctx.moveTo(q.x, q.y); });
    }
    ctx.stroke();
  }
}

// ---------- route planner (viewer/planner.py, /api/planner) ----------
// Routes the original navigation software calculates in the simulator, asked for here between
// two towns or two points picked on the map, optionally on a second disc for comparison.
const PLAN_COLORS = ["#1f6fff", "#e8590c", "#2b8a3e", "#9c36b5", "#c92a2a", "#0b7285", "#5c940d", "#d6336c"];
const COMPARE_BAND = "rgba(242,183,5,0.8)";
const planner = { plans: [], boxes: [], details: new Map(), hidden: new Set(), selected: null, pick: null, timer: null };

function planColor(id) { return PLAN_COLORS[(id - 1) % PLAN_COLORS.length]; }
function formatPoint(lon, lat) { return `${lat.toFixed(5)}, ${lon.toFixed(5)}`; }
function kmText(m) { return m == null ? "?" : (m / 1000).toFixed(1) + " km"; }

// A point as navbox.place() reads it: "lat, lon" or "50.08 N 14.43 E"; null for a town.
function parsePoint(text) {
  const m = /^\s*([-+]?\d+(?:\.\d+)?)\s*([NSEW]?)\s*[,;\s]\s*([-+]?\d+(?:\.\d+)?)\s*([NSEW]?)\s*$/i.exec(text || "");
  if (!m) return null;
  const sign = side => (/^[SW]$/i.test(side) ? -1 : 1);
  const a = parseFloat(m[1]) * sign(m[2]), b = parseFloat(m[3]) * sign(m[4]);
  const swap = /^[EW]$/i.test(m[2]) || /^[NS]$/i.test(m[4]);
  const lat = swap ? b : a, lon = swap ? a : b;
  return Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { lon, lat } : null;
}

function resultText(r) {
  switch (r.state) {
    case "waiting": return "waiting for the software to start";
    case "calculating": return `calculating, ${r.seconds || 0} s` + (r.found ? ` (first answer ${kmText(r.found.metres)})` : "");
    case "done": return `${kmText(r.metres)}, ${r.links} links`;
    case "failed": return "failed: " + (r.error || "?");
    default: return r.state || "?";
  }
}

async function askRoute() {
  const start = $("plan-start").value.trim(), destination = $("plan-dest").value.trim();
  const compare = $("plan-compare").value.trim();
  try { localStorage.setItem("planCompare", compare); } catch (e) { /* private mode */ }
  if (!start || !destination) { $("plan-note").textContent = "Give a start and a destination: CZ/TOWN, or pick a point on the map."; return; }
  $("plan-note").textContent = "Asking…";
  try {
    const r = await fetchJSON("/api/planner/route", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ start, destination, compare }) });
    planner.selected = r.id;
    $("plan-note").textContent = "";
  } catch (e) {
    $("plan-note").textContent = e.message;
    return;
  }
  await pollPlanner();
}

function planKey(plan) { return plan.results.map(r => r.state).join(","); }

async function pollPlanner() {
  clearTimeout(planner.timer);
  let s;
  try { s = await fetchJSON("/api/planner"); } catch (e) { $("plan-note").textContent = "Planner: " + e.message; return; }
  planner.plans = s.plans; planner.boxes = s.boxes;
  for (const plan of s.plans) {
    const have = planner.details.get(plan.id);
    if (plan.results.some(r => r.state === "done") && (!have || have.key !== planKey(plan))) {
      try {
        const d = await fetchJSON(`/api/planner/route/${plan.id}`);
        d.key = planKey(plan);
        planner.details.set(plan.id, d);
        if (planner.selected === plan.id) fitPlan(plan.id);
      } catch (e) { plan.note = e.message; }
    }
  }
  renderPlans();
  drawMap();
  const busy = s.boxes.some(b => b.state === "starting") ||
    s.plans.some(p => p.results.some(r => r.state !== "done" && r.state !== "failed"));
  if (busy) planner.timer = setTimeout(pollPlanner, 2000);
}

function renderPlans() {
  const list = $("plan-list");
  list.innerHTML = "";
  const starting = planner.boxes.filter(b => b.state !== "ready");
  for (const b of starting) {
    const div = document.createElement("div");
    div.className = "hint";
    div.textContent = `${b.name}: ${b.message}`;
    list.appendChild(div);
  }
  for (const plan of planner.plans) {
    const row = document.createElement("div");
    row.className = "plan-row" + (plan.id === planner.selected ? " selected" : "");
    const show = document.createElement("input");
    show.type = "checkbox"; show.checked = !planner.hidden.has(plan.id); show.title = "Show on the map";
    show.onchange = () => { if (show.checked) planner.hidden.delete(plan.id); else planner.hidden.add(plan.id); drawMap(); };
    const swatch = document.createElement("span");
    swatch.className = "plan-swatch"; swatch.style.background = planColor(plan.id);
    const label = document.createElement("span");
    label.className = "plan-label";
    label.textContent = `${plan.start} → ${plan.destination}: ` +
      plan.results.map((r, i) => (plan.results.length > 1 ? `${r.name} ` : "") + resultText(r)).join(" · ");
    label.title = "Show this route's roads and zoom to it";
    label.onclick = () => { planner.selected = plan.id; fitPlan(plan.id); renderPlans(); drawMap(); };
    const again = document.createElement("button");
    again.textContent = "↺"; again.title = "Put this route's places back into the fields";
    again.onclick = () => { $("plan-start").value = plan.start; $("plan-dest").value = plan.destination; drawMap(); };
    const drop = document.createElement("button");
    drop.textContent = "✕"; drop.title = "Remove from the list";
    drop.onclick = async () => {
      await fetchJSON(`/api/planner/route/${plan.id}/forget`, { method: "POST" }).catch(() => null);
      planner.details.delete(plan.id);
      if (planner.selected === plan.id) planner.selected = null;
      pollPlanner();
    };
    row.append(show, swatch, label, again, drop);
    list.appendChild(row);
  }
  renderPlanRoads();
}

function renderPlanRoads() {
  const box = $("plan-roads");
  box.innerHTML = "";
  const d = planner.details.get(planner.selected);
  if (!d) return;
  const title = document.createElement("div");
  title.className = "plan-roads-title";
  title.textContent = `${d.start} → ${d.destination}`;
  box.appendChild(title);
  d.results.forEach((r, i) => {
    const part = document.createElement("div");
    part.className = "plan-roads-disc";
    const head = document.createElement("div");
    const how = i === 0 ? "the coloured line" : "the yellow band";
    if (!r.roads) { head.textContent = `${r.name}: ${resultText(r)}`; part.appendChild(head); box.appendChild(part); return; }
    const problem = r.resolved !== r.links || !r.chain ? ` · ${r.resolved} of ${r.links} links found${r.chain ? "" : ", NOT one chain"}` : "";
    head.textContent = `${r.name} (${how}): ${kmText(r.softwareMetres)} by the software, ${kmText(r.metresAlong)} along the links, ` +
      `${r.links} links, ${r.seconds} s${problem}`;
    part.appendChild(head);
    if (r.apart && r.apart.length) {
      const ap = document.createElement("div");
      ap.className = "plan-apart";
      ap.textContent = "Away from the other disc's route: " + r.apart.map(a =>
        `km ${(a.from / 1000).toFixed(1)}–${(a.to / 1000).toFixed(1)} (${kmText(a.metres)}): ${a.roads.slice(0, 6).join(", ")}`).join("; ");
      part.appendChild(ap);
    } else if (r.apart) {
      const ap = document.createElement("div");
      ap.className = "plan-apart";
      ap.textContent = "Runs with the other disc's route all the way (never more than 250 m apart for 1 km).";
      part.appendChild(ap);
    }
    const table = document.createElement("table");
    table.className = "plan-roads-table";
    for (const road of r.roads) {
      const tr = document.createElement("tr");
      for (const text of [(road.at / 1000).toFixed(1), kmText(road.metres), road.name]) {
        const td = document.createElement("td"); td.textContent = text; tr.appendChild(td);
      }
      table.appendChild(tr);
    }
    part.appendChild(table);
    box.appendChild(part);
  });
}

// Zoom and pan so that the whole route fits the map.
function fitPlan(id) {
  const d = planner.details.get(id);
  const cache = mapCache[state.itemId];
  if (!d || !cache || !cache.main || !cache.main.points.length) return;
  const pts = [];
  for (const r of d.results) for (const piece of r.pieces || []) for (const p of piece) pts.push(p);
  if (!pts.length) return;
  const rect = $("map-canvas-wrap").getBoundingClientRect();
  const size = { w: rect.width || 800, h: rect.height || 600 };
  const view = computeViewport(cache.main, size);
  const world = pts.map(p => (view.geographic ? ed722World(p[0], p[1]) : { x: p[0], y: p[1] }));
  const xs = world.map(w => w.x), ys = world.map(w => w.y);
  const lo = { x: Math.min(...xs), y: Math.min(...ys) }, hi = { x: Math.max(...xs), y: Math.max(...ys) };
  const base = view.scale / mapState.zoom;
  const want = Math.min((size.w - 80) / Math.max(1e-9, hi.x - lo.x), (size.h - 80) / Math.max(1e-9, hi.y - lo.y));
  mapState.zoom = Math.min(32, Math.max(0.002, want / base));
  const scale = base * mapState.zoom, mid = { x: (lo.x + hi.x) / 2, y: (lo.y + hi.y) / 2 };
  mapState.pan = { x: -(mid.x - view.center.x) * scale, y: (mid.y - view.center.y) * scale };
}

function drawMarker(ctx, q, color, letter) {
  ctx.fillStyle = color; ctx.strokeStyle = "#fff"; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(q.x, q.y, 8, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#fff"; ctx.font = "bold 10px sans-serif"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.fillText(letter, q.x, q.y + 0.5);
  ctx.textAlign = "start"; ctx.textBaseline = "alphabetic";
}

function drawPlans(ctx, view) {
  ctx.lineCap = "round"; ctx.lineJoin = "round";
  const line = (pieces, color, width, dash) => {
    ctx.strokeStyle = color; ctx.lineWidth = width; ctx.setLineDash(dash || []);
    ctx.beginPath();
    for (const piece of pieces) piece.forEach((p, i) => { const q = view.project({ x: p[0], y: p[1] }); if (i) ctx.lineTo(q.x, q.y); else ctx.moveTo(q.x, q.y); });
    ctx.stroke(); ctx.setLineDash([]);
  };
  const shown = planner.plans.filter(p => !planner.hidden.has(p.id) && planner.details.has(p.id));
  shown.sort((a, b) => (a.id === planner.selected) - (b.id === planner.selected));     // the selected one on top
  for (const plan of shown) {
    const d = planner.details.get(plan.id), wide = plan.id === planner.selected ? 1.5 : 1;
    if (d.results[1] && d.results[1].pieces) line(d.results[1].pieces, COMPARE_BAND, 12 * wide);
    if (d.results[0] && d.results[0].pieces) {
      line(d.results[0].pieces, "rgba(255,255,255,0.9)", 6 * wide);
      line(d.results[0].pieces, planColor(plan.id), 3.5 * wide);
    }
    const at = (d.results[0] && d.results[0].positions) || [];
    if (at[0]) drawMarker(ctx, view.project({ x: at[0][0], y: at[0][1] }), "#2b8a3e", "A");
    if (at[1]) drawMarker(ctx, view.project({ x: at[1][0], y: at[1][1] }), "#c92a2a", "B");
  }
  // The places in the fields, before a route is asked for.
  for (const [id, color, letter] of [["plan-start", "rgba(43,138,62,0.75)", "A"], ["plan-dest", "rgba(201,42,42,0.75)", "B"]]) {
    const pt = parsePoint($(id).value);
    if (pt && view.geographic) drawMarker(ctx, view.project({ x: pt.lon * 72000, y: pt.lat / 0.000009 }), color, letter);
  }
}

// The next click on the map sets the start or the destination.
function startPick(which) {
  planner.pick = planner.pick === which ? null : which;
  $("plan-note").textContent = planner.pick ? `Click the map to set the ${which === "start" ? "start" : "destination"} (on a road).` : "";
  $("map-canvas").classList.toggle("picking", !!planner.pick);
}

function pickAt(view, p) {
  if (!view.geographic) { $("plan-note").textContent = "This tile has no geographic coordinates."; return; }
  const n = view.nativeFromScreen(p.x, p.y), g = ed722Geographic(n.x, n.y);
  $(planner.pick === "start" ? "plan-start" : "plan-dest").value = formatPoint(g.lon, g.lat);
  planner.pick = null;
  $("plan-note").textContent = "";
  $("map-canvas").classList.remove("picking");
  drawMap();
}

function updateOverlays(view, visible) {
  const hoverPanel = $("map-hover-panel");
  if (!view) { hoverPanel.textContent = ""; $("map-zoom-panel").textContent = ""; $("map-attribution").hidden = true; return; }
  const hovered = tilesAtPointer(visible, view, mapState.pointer);
  hoverPanel.innerHTML = "";
  if (!mapState.pointer) {
    hoverPanel.textContent = "Hover a tile to identify it";
  } else if (hovered.length === 0) {
    hoverPanel.textContent = "Outside known tile extents";
  } else {
    for (const t of hovered) {
      const div = document.createElement("div");
      div.textContent = t.name + (t.isMain ? " · main" : " · neighbor (click to open)");
      div.style.color = t.isMain ? "#46c8e0" : "#b07bf0";
      if (!t.isMain) {
        div.style.cursor = "pointer";
        div.style.pointerEvents = "auto";
        div.onclick = () => openNeighborTile(t.name);
      }
      hoverPanel.appendChild(div);
    }
    if (hovered.length > 1) {
      const d = document.createElement("div");
      d.textContent = "Overlapping extents";
      hoverPanel.appendChild(d);
    }
  }
  $("map-zoom-panel").textContent = `Drag to pan · scroll to zoom · click a hovered neighbor to open · ${mapState.zoom < 1 ? mapState.zoom.toPrecision(2) : mapState.zoom.toFixed(1)}×`;
  $("map-attribution").hidden = !(showOSM && view.geographic);
}

async function openNeighborTile(name) {
  const r = await fetchJSON(`/api/member-id/${encodeURIComponent(name)}`);
  if (r.id) await selectItem(r.id);
}

function exportGeometry() {
  const cache = mapCache[state.itemId];
  if (!cache || !cache.main) return;
  const payload = { sourceISO: state.discPath, member: state.currentItem, geometry: cache.main };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = (state.currentItem?.name || "tile") + ".geometry.json";
  document.body.appendChild(a); a.click(); a.remove();
  URL.revokeObjectURL(a.href);
}

// ---------- wiring ----------
function wireMapCanvas() {
  const canvas = $("map-canvas");
  let dragging = false, lastPos = null, dragged = false;

  canvas.addEventListener("wheel", e => {
    if (!state.itemId) return;
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    const cursor = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    mapState.pointer = cursor;
    const oldZoom = mapState.zoom;
    const newZoom = Math.min(32, Math.max(0.002, oldZoom * Math.exp(-e.deltaY * 0.0025)));
    if (newZoom !== oldZoom) {
      const center = { x: rect.width / 2, y: rect.height / 2 };
      const factor = newZoom / oldZoom;
      mapState.pan.x = cursor.x - center.x - (cursor.x - center.x - mapState.pan.x) * factor;
      mapState.pan.y = cursor.y - center.y - (cursor.y - center.y - mapState.pan.y) * factor;
      mapState.zoom = newZoom;
    }
    drawMap();
  }, { passive: false });

  canvas.addEventListener("mousedown", e => {
    const rect = canvas.getBoundingClientRect();
    lastPos = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    dragging = true; dragged = false;
    canvas.classList.add("dragging");
  });
  window.addEventListener("mousemove", e => {
    if (!state.itemId || state.tab !== "map") return;
    const rect = canvas.getBoundingClientRect();
    const p = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    if (dragging && lastPos) {
      const dx = p.x - lastPos.x, dy = p.y - lastPos.y;
      if (dx || dy) {
        if (Math.hypot(dx, dy) >= 2) dragged = true;
        mapState.pan.x += dx; mapState.pan.y += dy;
        mapState.pointer = null;
        lastPos = p;
        drawMap();
      }
      return;
    }
    const inside = e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom;
    mapState.pointer = inside ? p : null;
    drawMap();
  });
  window.addEventListener("mouseup", e => {
    if (!dragging) return;
    dragging = false;
    canvas.classList.remove("dragging");
    if (!dragged && state.itemId) {
      const rect = canvas.getBoundingClientRect();
      const p = { x: e.clientX - rect.left, y: e.clientY - rect.top };
      const inside = e.clientX >= rect.left && e.clientX <= rect.right && e.clientY >= rect.top && e.clientY <= rect.bottom;
      if (inside) {
        const cache = mapCache[state.itemId];
        if (cache && cache.main && cache.main.points.length) {
          const view = computeViewport(cache.main, { w: rect.width, h: rect.height });
          if (planner.pick) { pickAt(view, p); return; }
          const visible = buildVisibleLayers(cache);
          const nodeHit = nearestNode(visible, view, p);
          if (nodeHit) {
            mapState.selected = nodeHit;
            mapState.selectedEdge = null;
          } else {
            const edgeHit = nearestEdge(visible, view, p);
            mapState.selected = null;
            mapState.selectedEdge = edgeHit ? { name: edgeHit.name, index: edgeHit.index } : null;
          }
          drawMap();
        }
      }
    }
  });
  canvas.addEventListener("mouseleave", () => {
    if (!dragging) { mapState.pointer = null; if (state.tab === "map") drawMap(); }
  });
}

function init() {
  showOSM = localStorage.getItem("showOSMBackground") === "1";
  $("chk-osm").checked = showOSM;

  let lastISOPath = null;
  try { lastISOPath = localStorage.getItem("lastISOPath"); } catch (e) { /* private mode etc. */ }
  if (lastISOPath && !$("iso-path").value.trim()) $("iso-path").value = lastISOPath;

  $("open-btn").onclick = onOpenClick;
  for (const id of ["iso-path", "map-path"]) {
    $(id).addEventListener("keydown", e => { if (e.key === "Enter") onOpenClick(); });
  }

  document.querySelectorAll(".tab-btn").forEach(b => b.onclick = () => setTab(b.dataset.tab));

  $("extract-btn").onclick = () => {
    if (!state.itemId) return;
    window.location = `/api/item/${encodeURIComponent(state.itemId)}/download`;
  };
  $("md5-btn").onclick = async () => {
    if (!state.itemId) return;
    $("md5-btn").disabled = true;
    $("message-bar").textContent = `Computing MD5 of ${state.currentItem.name}…`;
    try {
      const j = await fetchJSON(`/api/item/${encodeURIComponent(state.itemId)}/md5`, { method: "POST" });
      if (j.result === "NO_REFERENCE") {
        $("message-bar").textContent = `${j.name} MD5: ${j.hash}. No reference hash is available for this internal file.`;
      } else {
        $("message-bar").textContent = `${j.name}: ${j.result} · MD5 ${j.hash} · expected ${j.expected}`;
      }
    } catch (e) { $("message-bar").textContent = e.message; }
    $("md5-btn").disabled = false;
  };

  $("group-select").onchange = async () => {
    state.group = $("group-select").value;
    const items = await loadItems();
    if (items.length) await selectItem(items[0].id);
  };
  $("search-input").oninput = debounce(() => { state.search = $("search-input").value; loadItems(); }, 200);

  $("zoom-out").onclick = () => { mapState.zoom = Math.max(0.002, mapState.zoom / 1.5); drawMap(); };
  $("zoom-in").onclick = () => { mapState.zoom = Math.min(32, mapState.zoom * 1.5); drawMap(); };
  $("zoom-fit").onclick = () => { mapState.zoom = 1; mapState.pan = { x: 0, y: 0 }; drawMap(); };
  $("chk-cross").onchange = () => drawMap();
  $("chk-nodes").onchange = () => drawMap();
  $("chk-tiers").onchange = () => drawMap();
  $("chk-bit16").onchange = () => drawMap();
  $("chk-multiplydig").onchange = () => drawMap();
  $("chk-pois").onchange = () => drawMap();
  $("chk-global-pois").onchange = () => drawMap();
  $("chk-gdb").onchange = () => { drawMap(); };
  $("btn-route").onclick = () => { loadRoute(); };
  $("plan-go").onclick = () => { askRoute(); };
  $("plan-pick-start").onclick = () => startPick("start");
  $("plan-pick-dest").onclick = () => startPick("destination");
  $("plan-swap").onclick = () => { const a = $("plan-start").value; $("plan-start").value = $("plan-dest").value; $("plan-dest").value = a; drawMap(); };
  for (const id of ["plan-start", "plan-dest"]) {
    $(id).onkeydown = e => { if (e.key === "Enter") askRoute(); };
    $(id).oninput = () => drawMap();
  }
  try { $("plan-compare").value = localStorage.getItem("planCompare") || ""; } catch (e) { /* private mode */ }
  pollPlanner();
  $("gdb-layer").onchange = () => { drawMap(); };
  $("chk-osm").onchange = () => {
    showOSM = $("chk-osm").checked;
    localStorage.setItem("showOSMBackground", showOSM ? "1" : "0");
    drawMap();
  };
  $("neighbor-level").onchange = () => { mapState.selected = null; mapState.selectedEdge = null; drawMap(); };
  $("name-highlight-btn").onclick = () => {
    const v = parseInt($("name-id-input").value, 10);
    mapState.highlightName = Number.isNaN(v) ? null : v;
    drawMap();
  };
  $("name-reset-btn").onclick = () => { mapState.highlightName = null; $("name-id-input").value = ""; drawMap(); };
  $("export-geometry-btn").onclick = exportGeometry;

  $("page-go").onclick = () => loadPage($("page-offset").value.trim());
  $("page-go-2").onclick = () => loadPage($("page-offset-2").value.trim());
  $("page-offset").addEventListener("keydown", e => { if (e.key === "Enter") loadPage($("page-offset").value.trim()); });
  $("page-offset-2").addEventListener("keydown", e => { if (e.key === "Enter") loadPage($("page-offset-2").value.trim()); });
  $("page-next-bytes").onclick = () => {
    const p = parseOffsetInput($("page-offset").value) ?? 0;
    loadPage(Math.min(Math.max(0, state.currentItemSize - 1), p + 512));
  };
  $("page-next-strings").onclick = () => {
    const p = parseOffsetInput($("page-offset-2").value) ?? 0;
    loadPage(Math.min(Math.max(0, state.currentItemSize - 1), p + 65536));
  };

  wireMapCanvas();
  window.addEventListener("resize", debounce(() => { if (state.tab === "map") drawMap(); }, 100));

  refreshState().then(s => { if (s.disc) loadGroupsAndItems(); });
  // The path is prefilled above; re-opening (which re-verifies the full ISO
  // via MD5) stays an explicit click rather than something a page refresh
  // triggers on its own.
}

init();
