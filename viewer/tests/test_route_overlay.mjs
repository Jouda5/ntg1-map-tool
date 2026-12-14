import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

const base = fs.readFileSync('viewer/static/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');

// A made-up answer of /api/route (no map data in the repository).
const ROUTE = { name: 'AA/ONE → AA/TWO', softwareMetres: 12345, metres: 12400, links: 3, resolved: 3, chain: true,
  tiles: ['AA00', 'AA01'], pieces: [[[0, 0], [100, 0], [100, 50]]], roads: [] };

function harness(answer) {
  const nodes = new Map(), calls = [], urls = [];
  const get = id => { if (!nodes.has(id)) nodes.set(id, { value: '', textContent: '', checked: false, style: {} }); return nodes.get(id); };
  const ctx = new Proxy({}, {
    get(t, k) { return k in t ? t[k] : (...a) => calls.push([k, ...a]); },
    set(t, k, v) { calls.push(['set', k, v]); t[k] = v; return true; },
  });
  const context = vm.createContext({
    document: { getElementById: get, createElement: () => ({ setAttribute() {} }), querySelectorAll: () => [] },
    fetch: async url => { urls.push(url); return answer.error ? { ok: false, status: 500, json: async () => answer } : { ok: true, json: async () => answer }; },
    setTimeout, clearTimeout, localStorage: { getItem: () => null, setItem() {} }, window: { devicePixelRatio: 1 },
  });
  vm.runInContext(base + `
    drawMap = () => { globalThis.redraws = (globalThis.redraws || 0) + 1; };
    globalThis.api = { loadRoute, drawRoute, routeNote };
  `, context);
  return { api: context.api, get, ctx, calls, urls, context };
}

test('a route file is fetched for the typed path and described', async () => {
  const h = harness(ROUTE);
  h.get('route-path').value = '~/routes/a b.json';
  await h.api.loadRoute();
  assert.deepEqual(h.urls, ['/api/route?path=' + encodeURIComponent('~/routes/a b.json')]);
  assert.equal(h.get('route-note').textContent, 'AA/ONE → AA/TWO: 12.3 km · 3 links · tiles AA00 AA01');
  assert.equal(h.context.redraws, 1);
});

test('the line is drawn twice (casing, then colour) through every point', async () => {
  const h = harness(ROUTE);
  h.get('route-path').value = 'x.json';
  await h.api.loadRoute();
  h.api.drawRoute(h.ctx, { project: p => ({ x: p.x * 2, y: p.y * 2 }) });
  assert.equal(h.calls.filter(c => c[0] === 'stroke').length, 2);
  assert.deepEqual(h.calls.filter(c => c[0] === 'moveTo').map(c => c.slice(1)), [[0, 0], [0, 0]]);
  assert.deepEqual(h.calls.filter(c => c[0] === 'lineTo').map(c => c.slice(1)), [[200, 0], [200, 100], [200, 0], [200, 100]]);
});

test('links that are not on the open disc are said so; an error or an empty path clears the line', async () => {
  const h = harness({ ...ROUTE, resolved: 2, chain: false });
  h.get('route-path').value = 'x.json';
  await h.api.loadRoute();
  assert.match(h.get('route-note').textContent, /2 of 3 links found, not one chain/);
  const bad = harness({ error: 'no finished route in the file' });
  bad.get('route-path').value = 'x.json';
  await bad.api.loadRoute();
  assert.equal(bad.get('route-note').textContent, 'Route: no finished route in the file');
  bad.api.drawRoute(bad.ctx, { project: p => p });
  assert.equal(bad.calls.filter(c => c[0] === 'stroke').length, 0);
  h.get('route-path').value = ' ';
  await h.api.loadRoute();
  assert.equal(h.get('route-note').textContent, '');
  h.calls.length = 0;
  h.api.drawRoute(h.ctx, { project: p => p });
  assert.equal(h.calls.length, 0);
});
