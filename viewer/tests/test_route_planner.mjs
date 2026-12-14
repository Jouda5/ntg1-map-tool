import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

const base = fs.readFileSync('viewer/static/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');

// Made-up answers of the planner endpoints (no map data in the repository).
const STATE = { boxes: [{ disc: '/d/new.iso', name: 'new.iso', state: 'ready', message: 'Ready' }],
  plans: [{ id: 1, start: 'CZ/BRNO', destination: '50.08100, 14.43000',
    results: [{ disc: '/d/new.iso', name: 'new.iso', state: 'done', metres: 5100, links: 3, seconds: 82.5 },
              { disc: '/d/v19.iso', name: 'v19.iso', state: 'calculating', seconds: 30, found: { metres: 5000, links: 2 } }] }] };
const DETAIL = { id: 1, start: 'CZ/BRNO', destination: '50.08100, 14.43000', results: [
  { name: 'new.iso', state: 'done', softwareMetres: 5100, metresAlong: 5150, links: 3, resolved: 3, chain: true, seconds: 82.5,
    pieces: [[[0, 0], [100, 0]]], positions: [[0, 0], [100, 0]],
    roads: [{ at: 0, metres: 5150, name: 'ROAD 1' }], apart: [] },
  { name: 'v19.iso', state: 'calculating', seconds: 30, positions: [] }] };

function element() {
  return { value: '', textContent: '', checked: false, style: {}, children: [], className: '',
    classList: { toggle() {}, remove() {}, add() {} },
    set innerHTML(v) { this.children = []; }, get innerHTML() { return ''; },
    appendChild(c) { this.children.push(c); return c; }, append(...c) { this.children.push(...c); },
    getBoundingClientRect: () => ({ width: 800, height: 600, left: 0, top: 0 }), setAttribute() {} };
}

function harness() {
  const nodes = new Map(), calls = [], posts = [];
  const get = id => { if (!nodes.has(id)) nodes.set(id, element()); return nodes.get(id); };
  const ctx = new Proxy({}, {
    get(t, k) { return k in t ? t[k] : (...a) => calls.push([k, ...a]); },
    set(t, k, v) { t[k] = v; return true; },
  });
  const context = vm.createContext({
    document: { getElementById: get, createElement: () => element(), querySelectorAll: () => [] },
    fetch: async (url, opts) => {
      if (opts && opts.method === 'POST') posts.push([url, opts.body ? JSON.parse(opts.body) : null]);
      const body = url === '/api/planner' ? STATE : url.startsWith('/api/planner/route/1') ? DETAIL : { id: 1 };
      return { ok: true, json: async () => body };
    },
    setTimeout: () => 0, clearTimeout() {}, localStorage: { getItem: () => null, setItem() {} }, window: { devicePixelRatio: 1 },
  });
  vm.runInContext(base + `
    drawMap = () => { globalThis.redraws = (globalThis.redraws || 0) + 1; };
    globalThis.api = { parsePoint, resultText, askRoute, pollPlanner, drawPlans, startPick, pickAt, planner, planColor };
  `, context);
  return { api: context.api, get, ctx, calls, posts };
}

test('points are read as the simulator reads them, towns are not points', () => {
  const { api } = harness();
  assert.deepEqual({ ...api.parsePoint('50.081, 14.43') }, { lon: 14.43, lat: 50.081 });
  assert.deepEqual({ ...api.parsePoint('50.081 N 14.43 E') }, { lon: 14.43, lat: 50.081 });
  assert.deepEqual({ ...api.parsePoint('14.43 E, 50.081 N') }, { lon: 14.43, lat: 50.081 });
  assert.equal(api.parsePoint('CZ/BRNO'), null);
  assert.equal(api.parsePoint('95, 10'), null);
});

test('a route is asked for, followed and listed with both discs', async () => {
  const { api, get, posts } = harness();
  get('plan-start').value = 'CZ/BRNO';
  get('plan-dest').value = '50.08100, 14.43000';
  get('plan-compare').value = '/d/v19.iso';
  await api.askRoute();
  assert.deepEqual(posts[0], ['/api/planner/route', { start: 'CZ/BRNO', destination: '50.08100, 14.43000', compare: '/d/v19.iso' }]);
  assert.equal(api.planner.selected, 1);
  assert.equal(api.planner.details.get(1).results[0].softwareMetres, 5100);
  const row = get('plan-list').children[0];
  const label = row.children.find(c => c.className === 'plan-label');
  assert.equal(label.textContent, 'CZ/BRNO → 50.08100, 14.43000: new.iso 5.1 km, 3 links · v19.iso calculating, 30 s (first answer 5.0 km)');
  const roads = get('plan-roads');
  assert.equal(roads.children[0].textContent, 'CZ/BRNO → 50.08100, 14.43000');
  assert.match(roads.children[1].children[0].textContent, /^new\.iso \(the coloured line\): 5\.1 km by the software, 5\.2 km along the links, 3 links, 82\.5 s$/);
});

test('a missing place is asked for before anything is sent', async () => {
  const { api, get, posts } = harness();
  get('plan-start').value = 'CZ/BRNO';
  await api.askRoute();
  assert.equal(posts.length, 0);
  assert.match(get('plan-note').textContent, /Give a start and a destination/);
});

test('routes and their places are drawn; a click while picking sets the place', async () => {
  const { api, get, ctx, calls } = harness();
  await api.pollPlanner();
  const view = { geographic: true, project: p => ({ x: p.x / 10, y: p.y / 10 }),
    nativeFromScreen: (x, y) => ({ x: 14.43 * 72000, y: 50.081 / 0.000009 }) };
  api.drawPlans(ctx, view);
  const strokes = calls.filter(c => c[0] === 'stroke').length;
  assert.equal(strokes, 2 + 2);                          // casing and line of the route, two markers' outlines
  assert.ok(calls.some(c => c[0] === 'fillText' && c[1] === 'A'));
  assert.ok(calls.some(c => c[0] === 'fillText' && c[1] === 'B'));
  api.startPick('destination');
  assert.equal(api.planner.pick, 'destination');
  api.pickAt(view, { x: 1, y: 1 });
  assert.equal(get('plan-dest').value, '50.08100, 14.43000');
  assert.equal(api.planner.pick, null);
});
