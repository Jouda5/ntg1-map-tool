'use strict';
// The head unit app (viewer/headunit.py): the car's navigation menus, each step a question to the
// original navigation software in the simulator (POST /api/unit/entry), routes through the viewer's
// route planner (POST /api/unit/route, GET /api/planner, GET /api/planner/route/ID).

const CRITERIA = { 1: 'Country', 2: 'Town', 3: 'Street', 4: 'Crossing', 5: 'House number', 6: 'Postcode', 16: 'Town part' };
const OFFERED = [1, 2, 6, 16, 3, 5, 4];          // what the app lets you enter (the software also offers POI search)
const FOLLOWS = { 1: 2, 2: 3, 3: 5 };               // the step the car goes on to by itself
const KEYS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
const PAGE = 9;                                    // names on one page of a list
const TARGETS = { destination: 'Destination', start: 'Starting point' };

const U = {
  screen: 'main', sel: 0, target: 'destination',
  address: { destination: [], start: [] },        // [criterion, text] pairs entered so far
  place: { destination: null, start: null },       // chosen places: {entry, label, lon, lat, described}
  next: [], speller: null, list: null, error: '', note: '',
  plan: null, progress: null, detail: null,
  disc: '', box: '', seq: 0,
};

// ---------- talking to the software ----------

const sleep = ms => new Promise(r => setTimeout(r, ms));

async function post(url, body) {
  const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await r.json();
  if (!r.ok || data.error) throw new Error(data.error || `HTTP ${r.status}`);
  return data;
}

async function ask(kind, entry, limit) {
  // One question of the destination entry; waits while the simulated box starts.
  for (let tries = 0; tries < 120; tries++) {
    const data = await post('/api/unit/entry', { ask: kind, entry, limit });
    if (data.state === 'ready') {
      if (U.box !== 'ready') { U.box = 'ready'; renderStatus(); }
      return data.answer;
    }
    if (data.state === 'failed') throw new Error(data.message);
    U.box = data.message || 'The navigation software is starting…';
    renderStatus();
    await sleep(2000);
  }
  throw new Error('The navigation software did not start.');
}

function failed(e) {
  U.error = String(e && e.message || e);
  render();
}

// ---------- what is shown ----------

function esc(s) {
  return String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

function label(pairs) {
  // An address as the car shows it: the town and what follows (the house number after the street).
  const parts = [];
  for (const [c, t] of pairs) {
    if (c === 1 && pairs.length > 1) continue;
    if (c === 5 && parts.length) parts[parts.length - 1] += ' ' + t;
    else if (c === 4 && parts.length) parts[parts.length - 1] += ' / ' + t;
    else parts.push(t);
  }
  return parts.join(', ');
}

function km(metres) {
  return metres == null ? '' : (metres >= 10000 ? (metres / 1000).toFixed(0) : (metres / 1000).toFixed(1)) + ' km';
}

function duration(ms) {
  if (!ms) return '';
  const minutes = Math.round(ms / 60000);
  return minutes >= 60 ? `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, '0')} min` : `${minutes} min`;
}

function rows() {
  // The selectable rows of the screen: [action, argument, enabled].
  if (U.screen === 'main') {
    return [['address', 'destination', true], ['address', 'start', true],
            ['guide', null, !!(U.place.destination && U.place.start)], ['route', null, !!U.detail || !!U.plan]];
  }
  if (U.screen === 'address') {
    const out = U.address[U.target].map((p, i) => ['edit', i, true]);
    for (const c of U.next) out.push(['spell', c, true]);
    out.push(['confirm', null, U.address[U.target].length > 1]);
    return out;
  }
  if (U.screen === 'list') return U.list.names.map((n, i) => ['pick', i, true]);
  return [];
}

function rowHtml(i, labelText, value, enabled = true, extra = '') {
  const cls = ['row', i === U.sel ? 'sel' : '', enabled ? '' : 'off'].join(' ');
  const head = labelText ? `<span class="label">${esc(labelText)}</span>` : '';
  return `<div class="${cls}" data-row="${i}">${head}<span class="value">${value}</span>${extra}</div>`;
}

function renderStatus() {
  setText('st-disc', U.disc);
  setText('st-box', U.box === 'ready' ? 'navigation software running' : U.box);
}

function setText(id, text) {
  const el = document.getElementById(id);
  if (el) el.textContent = text;
}

function render() {
  renderStatus();
  const body = document.getElementById('body');
  const soft = [];
  let html = '';
  const messages = (U.error ? `<div class="error">${esc(U.error)}</div>` : '') + (U.note ? `<div class="note">${esc(U.note)}</div>` : '');
  if (U.screen === 'main') {
    const d = U.place.destination, s = U.place.start;
    html = '<h2>Navigation</h2><div class="menu">' +
      rowHtml(0, 'Destination', d ? esc(d.label) : '<span class="note">enter an address</span>') +
      rowHtml(1, 'Starting point', s ? esc(s.label) : '<span class="note">no GPS in the simulator: enter where the car is</span>') +
      rowHtml(2, 'Start route guidance', '', !!(d && s)) +
      rowHtml(3, 'Route', U.detail ? esc(routeLine()) : U.plan ? 'being calculated' : '', !!(U.detail || U.plan)) +
      '</div>' + messages;
    soft.push(['address:destination', 'Destination'], ['address:start', 'Start'], ['guide', 'Guidance', !(d && s)]);
  } else if (U.screen === 'address') {
    const a = U.address[U.target];
    html = `<h2>${TARGETS[U.target]}: address entry</h2><div class="menu">`;
    a.forEach(([c, t], i) => { html += rowHtml(i, CRITERIA[c] || `Criterion ${c}`, esc(t)); });
    U.next.forEach((c, j) => { html += rowHtml(a.length + j, CRITERIA[c], '<span class="note">…</span>'); });
    const ok = a.length > 1;
    html += rowHtml(a.length + U.next.length, U.target === 'destination' ? 'Navigate here' : 'Use as starting point',
                    ok ? esc(label(a)) : '', ok) + '</div>';
    if (U.target === 'start') {
      html += '<div class="note">or a point: <input class="point" id="point" placeholder="latitude, longitude"> ' +
              '<button data-act="point">Use point</button></div>';
    }
    html += messages;
    soft.push(['back', 'Back'], ['clear', 'New entry', !a.length], ['confirm', 'OK', !ok]);
  } else if (U.screen === 'speller') {
    const sp = U.speller, a = U.address[U.target];
    const typed = sp.history[sp.history.length - 1];
    const shown = sp.unique.length >= typed.length ? sp.unique : typed;
    const keys = [...new Set([...KEYS, ...sp.letters])];
    html = `<h2>${CRITERIA[sp.criterion]}</h2><div class="crumbs">${esc(label(a) || '')}</div>` +
      `<div class="field">${esc(typed)}<span class="rest">${esc(shown.slice(typed.length))}</span><span class="cursor"></span></div>` +
      `<div class="note">${sp.count == null || sp.criterion === 5 ? '' : sp.count.count + (sp.count.more ? '+' : '') + (sp.count.count === 1 && !sp.count.more ? ' name' : ' names')}` +
      `${sp.whole ? ' · a whole name' : ''}${sp.busy ? ' · asking the software…' : ''}</div><div class="keys">` +
      keys.map(k => `<button data-key-char="${esc(k)}" ${sp.letters.includes(k) ? '' : 'disabled'}>${k === ' ' ? '␣' : esc(k)}</button>`).join('') +
      `<button class="wide" data-key-char=" " ${sp.letters.includes(' ') ? '' : 'disabled'}>space</button></div>` + messages;
    soft.push(['back', 'Back'], ['delete', 'Delete', sp.history.length < 2], ['list', 'List'],
              ['accept', 'OK', !(sp.whole || (sp.criterion === 5 && shown))]);
  } else if (U.screen === 'list') {
    const L = U.list;
    html = `<h2>${CRITERIA[U.speller.criterion]}: list</h2><div class="crumbs">${esc(label(U.address[U.target]))}</div><div class="list">`;
    L.names.forEach((n, i) => { html += rowHtml(i, '', esc(n.name) + (n.place ? '' : '<small>(no place of its own)</small>')); });
    if (!L.names.length) html += '<div class="note">The disc has no names here.</div>';
    html += '</div>' + messages;
    soft.push(['back', 'Back'], ['page:-1', 'Page up', !L.pages.length], ['page:1', 'Page down', !L.more], ['pickSel', 'OK']);
  } else if (U.screen === 'calc') {
    const p = U.progress || {};
    const seconds = p.seconds || 0;
    html = `<h2>Route guidance</h2><div class="crumbs">${esc(U.place.start.label)} → ${esc(U.place.destination.label)}</div>` +
      `<div class="big">${p.state === 'failed' ? 'No route' : 'The route is being calculated…'}</div>` +
      `<div class="bar"><div style="width:${Math.min(100, seconds / 0.9)}%"></div></div>` +
      `<div class="note">${seconds ? `${seconds} simulated seconds` : ''}${p.found ? ` · first route: ${km(p.found.metres)}` : ''}` +
      `${p.note ? ' · ' + esc(p.note) : ''}</div>` + (p.state === 'failed' ? `<div class="error">${esc(p.error)}</div>` : '') + messages;
    soft.push(['main', 'Navigation']);
  } else if (U.screen === 'route') {
    const r = U.detail;
    html = `<h2>Route</h2><div class="crumbs">${esc(U.detail.start)} → ${esc(U.detail.destination)}</div>` +
      `<div class="big">${esc(routeLine())}</div><div class="route-top"><canvas id="route-map" width="360" height="300"></canvas>` +
      '<div class="roads"><table>' + (r.roads || []).map(s =>
        `<tr><td class="km">${km(s.at)}</td><td>${esc(s.name)}</td><td class="km">${km(s.metres)}</td></tr>`).join('') +
      '</table></div></div>' + messages;
    soft.push(['main', 'Navigation'], ['address:destination', 'New destination'], ['viewer', 'Viewer map']);
  }
  if (body) body.innerHTML = html;
  const keys = document.getElementById('softkeys');
  if (keys) {
    keys.innerHTML = soft.map(([act, text, off]) => `<button data-act="${act}" ${off ? 'disabled' : ''}>${esc(text)}</button>`).join('');
  }
  if (U.screen === 'route') drawRoute();
}

function routeLine() {
  const r = U.detail;
  if (!r) return '';
  return [km(r.softwareMetres), duration(r.eta)].filter(Boolean).join(' · ') +
    (r.softwareMetres && r.metresAlong && Math.abs(r.metresAlong - r.softwareMetres) > 200 ? ` (roads add up to ${km(r.metresAlong)})` : '');
}

function drawRoute() {
  const canvas = document.getElementById('route-map');
  const r = U.detail;
  if (!canvas || !canvas.getContext || !r) return;
  const g = canvas.getContext('2d');
  const pts = [...(r.pieces || []).flat(), ...(r.positions || [])];
  g.fillStyle = '#04101f';
  g.fillRect(0, 0, canvas.width, canvas.height);
  if (!pts.length) return;
  // map units: longitude * 72000, latitude / 0.000009; drawn equirectangular
  const lat = pts.reduce((s, p) => s + p[1], 0) / pts.length * 0.000009;
  const kx = Math.cos(lat * Math.PI / 180) / 72000, ky = 0.000009;
  const xs = pts.map(p => p[0] * kx), ys = pts.map(p => p[1] * ky);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const scale = Math.min((canvas.width - 30) / Math.max(x1 - x0, 1e-9), (canvas.height - 30) / Math.max(y1 - y0, 1e-9));
  const at = p => [15 + (p[0] * kx - x0) * scale + ((canvas.width - 30) - (x1 - x0) * scale) / 2,
                   canvas.height - 15 - (p[1] * ky - y0) * scale - ((canvas.height - 30) - (y1 - y0) * scale) / 2];
  g.lineCap = g.lineJoin = 'round';
  for (const [width, colour] of [[6, '#ffffff'], [3.5, '#2f8cff']]) {
    g.strokeStyle = colour;
    g.lineWidth = width;
    for (const piece of r.pieces || []) {
      g.beginPath();
      piece.forEach((p, i) => { const [x, y] = at(p); if (i) g.lineTo(x, y); else g.moveTo(x, y); });
      g.stroke();
    }
  }
  (r.positions || []).forEach((p, i) => {
    const [x, y] = at(p);
    g.fillStyle = i ? '#e5484d' : '#30a46c';
    g.beginPath();
    g.arc(x, y, 6, 0, 2 * Math.PI);
    g.fill();
  });
}

// ---------- what the keys do ----------

async function openAddress(target) {
  U.target = target;
  U.screen = 'address';
  U.sel = 0;
  U.error = U.note = '';
  render();
  if (!U.address[target].length) {
    await startSpeller(1);
    return;
  }
  await refreshNext();
}

async function refreshNext() {
  try {
    const a = await ask('criteria', U.address[U.target]);
    U.next = a.criteria.map(c => c.id).filter(c => OFFERED.includes(c) && !U.address[U.target].some(p => p[0] === c));
  } catch (e) {
    U.next = [];
    U.error = String(e.message || e);
  }
  render();
}

async function startSpeller(criterion) {
  U.speller = { criterion, history: [''], unique: '', letters: '', whole: false, count: null, busy: false };
  U.screen = 'speller';
  U.error = '';
  render();
  await spellUpdate();
}

async function spellUpdate() {
  const sp = U.speller;
  const text = sp.history[sp.history.length - 1];
  const seq = ++U.seq;
  const entry = [...U.address[U.target], [sp.criterion, text]];
  sp.busy = true;
  render();
  try {
    const [spell, count] = await Promise.all([ask('spell', entry), ask('count', entry, 100000)]);
    if (seq !== U.seq || U.speller !== sp) return;
    Object.assign(sp, { unique: spell.unique, letters: spell.letters, whole: spell.whole, count, busy: false });
  } catch (e) {
    if (seq === U.seq) { sp.busy = false; U.error = String(e.message || e); }
  }
  render();
}

async function typeChar(ch) {
  const sp = U.speller;
  if (!sp) return;
  const typed = sp.history[sp.history.length - 1];
  const shown = sp.unique.length >= typed.length ? sp.unique : typed;
  if (shown.length > typed.length && shown[typed.length] === ch) {   // typing what the software filled in already
    sp.history.push(typed + ch);
    render();
    return;
  }
  if (!sp.letters.includes(ch)) return;
  sp.history.push(shown + ch);
  await spellUpdate();
}

async function deleteChar() {
  const sp = U.speller;
  if (!sp || sp.history.length < 2) return;
  sp.history.pop();
  await spellUpdate();
}

async function accept() {
  const sp = U.speller;
  const typed = sp.history[sp.history.length - 1];
  const text = sp.unique.length >= typed.length ? sp.unique : typed;
  if (sp.whole || (sp.criterion === 5 && text)) await choose(text);
  else await openList();
}

async function choose(name) {
  const c = U.speller.criterion;
  U.address[U.target].push([c, name]);
  U.place[U.target] = null;
  U.list = null;
  save();
  U.screen = 'address';
  U.sel = 0;
  await refreshNext();
  if (FOLLOWS[c] && U.next.includes(FOLLOWS[c])) await startSpeller(FOLLOWS[c]);
  else U.sel = U.address[U.target].length + U.next.length;   // on "Navigate here"
  render();
}

async function openList() {
  const sp = U.speller;
  const typed = sp.history[sp.history.length - 1];
  U.list = { from: sp.unique.length >= typed.length ? sp.unique : typed, pages: [], names: [], more: false };
  U.screen = 'list';
  U.sel = 0;
  await loadList(U.list.from, false);
}

async function loadList(from, skipFirst) {
  const L = U.list;
  try {
    const a = await ask('list', [...U.address[U.target], [U.speller.criterion, from]], PAGE + (skipFirst ? 1 : 0));
    let names = a.names;
    if (skipFirst && names.length && names[0].name === from) names = names.slice(1);
    Object.assign(L, { names: names.slice(0, PAGE), more: a.more || names.length > PAGE, start: from });
  } catch (e) {
    U.error = String(e.message || e);
  }
  U.sel = 0;
  render();
}

async function page(step) {
  const L = U.list;
  if (step > 0 && L.more && L.names.length) {
    L.pages.push([L.start, L.skipped]);
    L.skipped = true;
    await loadList(L.names[L.names.length - 1].name, true);
  } else if (step < 0 && L.pages.length) {
    const [from, skipped] = L.pages.pop();
    L.skipped = skipped;
    await loadList(from, skipped);
  }
}

async function confirm() {
  const a = U.address[U.target];
  if (a.length < 2) return;
  try {
    const d = await ask('detail', a);
    if (!d.place) {
      U.error = 'The software knows no position for this address: enter a street, a house number or another town.';
      render();
      return;
    }
    U.place[U.target] = { entry: a.map(p => [...p]), label: label(a), lon: d.place.lon, lat: d.place.lat, described: d.pairs };
    U.error = '';
    const range = d.pairs.find(p => p[0] === 5);
    U.note = `${TARGETS[U.target]}: ${label(a)} at ${d.place.lat.toFixed(5)}, ${d.place.lon.toFixed(5)}` +
      (range ? ` (the disc has house numbers ${range[1]} there)` : '');
    save();
    U.screen = 'main';
    U.sel = U.place.destination && U.place.start ? 2 : U.target === 'destination' ? 1 : 0;
    render();
  } catch (e) { failed(e); }
}

function usePoint() {
  const input = document.getElementById('point');
  const m = /^\s*([-+]?\d+(?:\.\d+)?)\s*[,;\s]\s*([-+]?\d+(?:\.\d+)?)\s*$/.exec(input ? input.value : '');
  if (!m || Math.abs(+m[1]) > 90 || Math.abs(+m[2]) > 180) {
    U.error = 'Give the point as latitude, longitude in degrees, e.g. 50.0810, 14.4300.';
    render();
    return;
  }
  const lat = +m[1], lon = +m[2];
  U.place.start = { label: `${lat.toFixed(5)}, ${lon.toFixed(5)}`, lon, lat };
  U.error = '';
  save();
  U.screen = 'main';
  U.sel = 2;
  render();
}

function placeArg(p) {
  return p.entry ? { entry: p.entry, label: p.label } : { lon: p.lon, lat: p.lat, label: p.label };
}

async function guide() {
  if (!(U.place.destination && U.place.start)) return;
  try {
    const { id } = await post('/api/unit/route', { start: placeArg(U.place.start), destination: placeArg(U.place.destination) });
    U.plan = id;
    U.detail = null;
    U.progress = { state: 'waiting', seconds: 0 };
    U.screen = 'calc';
    U.error = U.note = '';
    render();
    pollRoute(id);
  } catch (e) { failed(e); }
}

async function pollRoute(id) {
  while (U.plan === id) {
    try {
      const r = await fetch('/api/planner');
      const state = await r.json();
      const plan = (state.plans || []).find(p => p.id === id);
      const result = plan && plan.results[0];
      if (!result) throw new Error('The route was forgotten.');
      U.progress = result;
      if (result.state === 'done') {
        U.note = 'The route was found; reading its roads from the disc…';
        render();
        const detail = await (await fetch(`/api/planner/route/${id}`)).json();
        if (detail.error) throw new Error(detail.error);
        if (U.plan !== id) return;
        U.detail = Object.assign({ start: detail.start, destination: detail.destination }, detail.results[0]);
        U.note = '';
        if (U.screen === 'calc') U.screen = 'route';
        render();
        return;
      }
      if (result.state === 'failed') { render(); return; }
      if (U.screen === 'calc') render();
    } catch (e) {
      U.error = String(e.message || e);
      render();
      return;
    }
    await sleep(2000);
  }
}

async function back() {
  U.error = U.note = '';
  if (U.screen === 'list') { U.screen = 'speller'; render(); return; }
  if (U.screen === 'speller' || U.screen === 'calc' || U.screen === 'route') {
    U.screen = U.screen === 'speller' ? 'address' : 'main';
    U.sel = 0;
    render();
    if (U.screen === 'address') await refreshNext();
    return;
  }
  U.screen = 'main';
  U.sel = 0;
  render();
}

async function activate(i) {
  const row = rows()[i];
  if (!row || !row[2]) return;
  const [action, arg] = row;
  if (action === 'address') await openAddress(arg);
  else if (action === 'guide') await guide();
  else if (action === 'route') { U.screen = U.detail ? 'route' : 'calc'; render(); }
  else if (action === 'edit') {
    const c = U.address[U.target][arg][0];
    U.address[U.target] = U.address[U.target].slice(0, arg);
    U.place[U.target] = null;
    await startSpeller(c);
  } else if (action === 'spell') await startSpeller(arg);
  else if (action === 'confirm') await confirm();
  else if (action === 'pick') await choose(U.list.names[arg].name);
}

async function act(name) {
  const [what, arg] = name.split(':');
  if (what === 'address') await openAddress(arg);
  else if (what === 'guide') await guide();
  else if (what === 'back') await back();
  else if (what === 'main') { U.screen = 'main'; U.sel = 0; render(); }
  else if (what === 'clear') {
    U.address[U.target] = [];
    U.place[U.target] = null;
    save();
    await startSpeller(1);
  } else if (what === 'confirm') await confirm();
  else if (what === 'delete') await deleteChar();
  else if (what === 'list') await openList();
  else if (what === 'accept') await accept();
  else if (what === 'page') await page(+arg);
  else if (what === 'pickSel') await activate(U.sel);
  else if (what === 'point') usePoint();
  else if (what === 'viewer') window.open('/', '_blank');
}

async function hardKey(key) {
  if (key === 'navi') { U.screen = 'main'; U.sel = 0; U.error = ''; render(); return; }
  if (key === 'back') { await back(); return; }
  if (U.screen === 'speller') {
    if (key === 'ok') await accept();
    else if (key === 'down') await openList();
    return;
  }
  const n = rows().length;
  if (key === 'up' || key === 'down') {
    if (!n) return;
    if (U.screen === 'list' && key === 'down' && U.sel === n - 1 && U.list.more) { await page(1); return; }
    if (U.screen === 'list' && key === 'up' && U.sel === 0 && U.list.pages.length) { await page(-1); U.sel = rows().length - 1; render(); return; }
    const all = rows();
    let i = U.sel;
    do { i = (i + (key === 'up' ? n - 1 : 1)) % n; } while (!all[i][2] && i !== U.sel);   // past rows that are off
    U.sel = i;
    render();
  } else if (key === 'ok') await activate(U.sel);
}

// Keys and clicks are handled one after the other, each once the software has answered the one before,
// so that typing ahead works as in the car.
let queue = Promise.resolve();
function later(f) {
  queue = queue.then(f).catch(failed);
  return queue;
}

function onKeyDown(e) {
  if (e.target && e.target.tagName === 'INPUT') {
    if (e.key === 'Enter') later(usePoint);
    return;
  }
  const map = { Escape: 'back', Enter: 'ok', ArrowUp: 'up', ArrowDown: 'down' };
  if (map[e.key]) { e.preventDefault(); later(() => hardKey(map[e.key])); return; }
  if (e.key === 'Backspace') { e.preventDefault(); later(() => U.screen === 'speller' && deleteChar()); return; }
  if (e.key === 'PageDown' || e.key === 'PageUp') { later(() => U.screen === 'list' && page(e.key === 'PageDown' ? 1 : -1)); return; }
  if (e.key.length === 1 && !e.ctrlKey && !e.metaKey) {
    e.preventDefault();
    const ch = e.key.toUpperCase();
    later(() => {
      const sp = U.speller;
      if (U.screen !== 'speller' || !sp) return;
      const plain = ch.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      return typeChar(sp.letters.includes(ch) || sp.unique.includes(ch) ? ch : plain);
    });
  }
}

function onClick(e) {
  const t = e.target.closest ? e.target.closest('[data-act],[data-key-char],[data-row],[data-key]') : null;
  if (!t) return;
  if (t.dataset.act) later(() => act(t.dataset.act));
  else if (t.dataset.keyChar !== undefined) later(() => typeChar(t.dataset.keyChar));
  else if (t.dataset.key) later(() => hardKey(t.dataset.key));
  else if (t.dataset.row !== undefined) {
    const i = +t.dataset.row;
    later(() => {
      if (U.sel === i || U.screen !== 'list') return activate(i);
      U.sel = i;
      render();
    });
  }
}

// ---------- remembered between visits ----------

function save() {
  try { localStorage.setItem('ntg1-unit', JSON.stringify({ address: U.address, place: U.place })); } catch (e) { /* private mode */ }
}

function restore() {
  try {
    const saved = JSON.parse(localStorage.getItem('ntg1-unit') || 'null');
    if (saved && saved.address && saved.place) Object.assign(U, { address: saved.address, place: saved.place });
  } catch (e) { /* nothing saved */ }
}

async function init() {
  restore();
  document.addEventListener('click', onClick);
  document.addEventListener('keydown', onKeyDown);
  try {
    const s = await (await fetch('/api/state')).json();
    U.disc = s.disc ? s.disc.path.split('/').pop() : 'no disc open';
    if (!s.disc) U.error = 'Open a disc in the viewer first (the navigation software comes from that disc).';
    else later(() => ask('criteria', []));                // starts the simulated box at once
  } catch (e) { U.error = String(e); }
  render();
}

init();
