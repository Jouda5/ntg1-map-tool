import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

const base = fs.readFileSync('viewer/static/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');

// Synthetic features in native coordinates (no map data in the repository).
export const FEATURES = [
  { form: 'polygon', attribute: 0x10, name: null, points: [[0, 0], [1000, 0], [1000, 1000]] },
  { form: 'polyline', attribute: 0x420006, name: 'RUE A', points: [[10, 10], [500, 20], [900, 30]] },
  { form: 'polyline', attribute: 0x0c, name: null, points: [[0, 900], [1000, 900]] },
  { form: 'point', attribute: 37, name: 'PLACE B', points: [[400, 400]] },
];

export function harness(features, { checked = true, zoom = 3, layer = '0' } = {}) {
  const nodes = new Map(), calls = [], urls = [];
  function get(id) {
    if (!nodes.has(id)) nodes.set(id, { value: '', textContent: '', checked: false, hidden: false, style: {} });
    return nodes.get(id);
  }
  get('chk-gdb').checked = checked;
  get('gdb-layer').value = layer;
  const ctx = new Proxy({}, {
    get(t, k) { return k in t ? t[k] : (...a) => calls.push([k, ...a]); },
    set(t, k, v) { calls.push(['set', k, v]); t[k] = v; return true; },
  });
  const context = vm.createContext({
    document: { getElementById: get, createElement: () => ({ setAttribute() {} }), querySelectorAll: () => [] },
    fetch: async url => { urls.push(url); return { ok: true, json: async () => ({ layer: 0, features }) }; },
    setTimeout, clearTimeout, localStorage: { getItem: () => null, setItem() {} }, window: { devicePixelRatio: 1 },
  });
  vm.runInContext(base + `
    drawMap = () => { globalThis.redraws = (globalThis.redraws || 0) + 1; };
    mapState.zoom = ${zoom};
    state.tab = 'map';
    globalThis.api = { drawGdbLayer, ensureGdb };
  `, context);
  const view = { project: p => ({ x: p.x, y: p.y }) };
  const cache = {}, main = { tileBounds: { minX: 1, minY: 2, maxX: 3, maxY: 4 }, points: [] };
  return { context, api: context.api, ctx, calls, urls, get, view, cache, main };
}

const flush = () => new Promise(r => setTimeout(r, 0));

test('unchecked layer draws nothing and fetches nothing', async () => {
  const h = harness(FEATURES, { checked: false });
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  await flush();
  assert.equal(h.urls.length, 0);
  assert.equal(h.calls.length, 0);
});

test('fetches the tile rectangle for the chosen layer, then draws all three forms', async () => {
  const h = harness(FEATURES, { layer: '2' });
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  assert.equal(h.urls.length, 1);
  assert.match(h.urls[0], /^\/api\/gdb\/features\?minX=1&minY=2&maxX=3&maxY=4&layer=2$/);
  await flush();
  assert.equal(h.context.redraws, 1);
  assert.match(h.get('gdb-note').textContent, /1 polygons · 2 polylines · 1 points/);
  h.calls.length = 0;
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  assert.equal(h.urls.length, 1, 'cached per layer');
  const names = h.calls.map(c => c[0]);
  assert.equal(names.filter(n => n === 'fill').length, 2);       // polygon + point dot
  assert.equal(names.filter(n => n === 'stroke').length, 2);     // two polylines
  assert.ok(h.calls.some(c => c[0] === 'fillText' && c[1] === 'PLACE B'));
  assert.ok(h.calls.some(c => c[0] === 'set' && c[1] === 'fillStyle' && c[2] === 'rgba(60,120,220,0.30)'));
});

test('overlapping labels are skipped', async () => {
  const crowded = [
    { form: 'point', attribute: 1, name: 'FIRST LABEL', points: [[100, 100]] },
    { form: 'point', attribute: 1, name: 'SECOND LABEL', points: [[102, 101]] },
    { form: 'point', attribute: 1, name: 'FAR AWAY', points: [[600, 600]] },
  ];
  const h = harness(crowded);
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  await flush();
  h.calls.length = 0;
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  const drawn = h.calls.filter(c => c[0] === 'fillText').map(c => c[1]);
  assert.deepEqual(drawn, ['FIRST LABEL', 'FAR AWAY']);
  assert.equal(h.calls.filter(c => c[0] === 'fill').length, 3, 'every point keeps its dot');
});

test('labels are hidden when zoomed out', async () => {
  const h = harness(FEATURES, { zoom: 1 });
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  await flush();
  h.calls.length = 0;
  h.api.drawGdbLayer(h.ctx, h.view, h.cache, h.main);
  assert.ok(!h.calls.some(c => c[0] === 'fillText'));
});
