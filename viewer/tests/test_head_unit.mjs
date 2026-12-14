import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

// The head unit app (viewer/static/unit.js) against made-up answers of /api/unit/entry.
const source = fs.readFileSync('viewer/static/unit.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');
const TOWNS = ['BRANKA', 'BRNIK', 'BRNO', 'PRAHA'];

function harness() {
  const nodes = new Map(), asked = [];
  const element = () => ({ textContent: '', innerHTML: '', value: '', dataset: {} });
  const answer = body => {
    const [c, text] = body.entry[body.entry.length - 1] || [0, ''];
    const names = c === 2 ? TOWNS : c === 1 ? ['CZ'] : [];
    const fitting = names.filter(n => n.startsWith(text));
    let unique = fitting.length ? fitting.reduce((a, b) => { let i = 0; while (a[i] && a[i] === b[i]) i++; return a.slice(0, i); }) : text;
    const letters = [...new Set(fitting.filter(n => n.length > unique.length).map(n => n[unique.length]))].join('');
    if (body.ask === 'spell') return { unique, letters, whole: fitting.includes(unique) };
    if (body.ask === 'count') return { count: fitting.length, more: false };
    if (body.ask === 'criteria') return { criteria: body.entry.length === 1 ? [{ id: 2 }] : body.entry.length === 2 ? [{ id: 3 }] : [] };
    if (body.ask === 'list') return { names: names.filter(n => n >= text).slice(0, body.limit).map(n => ({ name: n, place: true })), more: false };
    if (body.ask === 'detail') return { pairs: body.entry, place: { lon: 16.6, lat: 49.2 } };
  };
  const context = vm.createContext({
    document: { getElementById: id => { if (!nodes.has(id)) nodes.set(id, element()); return nodes.get(id); }, addEventListener() {} },
    fetch: async (url, opts) => {
      const body = opts && opts.body ? JSON.parse(opts.body) : null;
      if (body && url === '/api/unit/entry') asked.push(body.ask);
      return { ok: true, json: async () => url === '/api/unit/entry' ? { state: 'ready', answer: answer(body) } : { id: 7 } };
    },
    localStorage: { getItem: () => null, setItem() {} }, setTimeout, Promise, JSON, Math, Set, String, Object, Array, console,
  });
  vm.runInContext(source + '\nthis.U = U; this.api = { label, km, duration, openAddress, typeChar, accept, deleteChar, confirm, rows };', context);
  return { context, asked, nodes };
}

test('labels, distances and times as the car shows them', () => {
  const { context: { api } } = harness();
  assert.equal(api.label([[1, 'CZ'], [2, 'BRNO'], [3, 'HLAVNI'], [5, '4']]), 'BRNO, HLAVNI 4');
  assert.equal(api.label([[1, 'CZ']]), 'CZ');
  assert.equal(api.label([[1, 'CZ'], [2, 'BRNO'], [3, 'HLAVNI'], [4, 'DLOUHA']]), 'BRNO, HLAVNI / DLOUHA');
  assert.equal(api.km(206497), '206 km');
  assert.equal(api.km(2055), '2.1 km');
  assert.equal(api.duration(6632080), '1 h 51 min');
  assert.equal(api.duration(1203776), '20 min');
});

test('a town spelled letter by letter, filled in by the software', async () => {
  const { context: { U, api }, asked } = harness();
  await api.openAddress('destination');              // an empty address starts with the country
  assert.equal(U.screen, 'speller');
  assert.equal(U.speller.criterion, 1);
  await api.typeChar('C');
  assert.equal(U.speller.unique, 'CZ');
  await api.typeChar('Z');                            // already filled in: no question
  await api.accept();                                 // on to the town by itself
  assert.equal(U.speller.criterion, 2);
  assert.equal(JSON.stringify(U.address.destination), JSON.stringify([[1, 'CZ']]));
  await api.typeChar('B');
  assert.equal(U.speller.unique, 'BR');
  assert.equal(U.speller.letters, 'AN');
  await api.typeChar('X');                            // not on the disc: ignored
  assert.equal(U.speller.history.length, 2);
  await api.typeChar('N');
  await api.typeChar('O');
  assert.equal(U.speller.whole, true);
  await api.deleteChar();
  assert.equal(U.speller.history[U.speller.history.length - 1], 'BRN');
  await api.typeChar('O');
  await api.accept();
  assert.equal(JSON.stringify(U.address.destination), JSON.stringify([[1, 'CZ'], [2, 'BRNO']]));
  assert.equal(U.speller.criterion, 3);               // the street next
  assert.ok(asked.includes('count'));
  U.screen = 'address';
  await api.confirm();
  assert.equal(U.screen, 'main');
  assert.equal(U.place.destination.label, 'BRNO');
  assert.equal(U.place.destination.lat, 49.2);
});
