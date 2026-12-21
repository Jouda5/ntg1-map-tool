import { test } from "node:test";
import assert from "node:assert/strict";
import {
  toggleRegion, selectAll, regionTitle, nameCodes, countryAt, isBorder, paintCountries, stepFor,
  buildRequest, DEFAULT_OPTIONS, osmReady, keptOriginal, keptRegions, osmCountries, osmPlanRequest,
  toggleCode, wholeDisc, countryStatus, COUNTRY_COLOURS, darker,
} from "../js/state.js";
import { next, prev, STEPS } from "../js/steps.js";
import { t, fill } from "../js/i18n.js";

const names = { FR: "France", MO: "Monaco", AN: "Andorra", BE: "Belgium", PL: "Poland", CZ: "Czech Republic",
  HU: "Hungary", SK: "Slovakia", RO: "Romania" };
const regions = [
  { id: 0, countries: ["FR", "MO", "AN"], tiles: 504 },
  { id: 1, countries: ["BE"], tiles: 60 },
  { id: 6, countries: ["PL", "CZ", "HU", "SK", "RO"], tiles: 700 },
];

test("selection reducer", () => {
  assert.deepEqual(toggleRegion([3, 1], 0), [0, 1, 3]);
  assert.deepEqual(toggleRegion([0, 1, 3], 1), [0, 3]);
  assert.deepEqual(selectAll(regions), [0, 1, 6]);
});

test("region titles", () => {
  assert.deepEqual(regionTitle(regions[0], names), { title: "France, Monaco, Andorra", more: 0, all: ["France", "Monaco", "Andorra"] });
  const big = regionTitle(regions[2], names);
  assert.equal(big.title, "Poland");
  assert.equal(big.more, 4);
  assert.equal(regionTitle({ countries: ["XX"] }, names).title, "XX");
});

test("file name codes: largest region first", () => {
  assert.deepEqual(nameCodes([0, 1, 6], regions), ["PL", "CZ", "HU", "SK", "RO", "FR", "MO", "AN", "BE"]);
});

test("pixels, borders and painting", () => {
  // 3 x 2 image: countries 1 and 2, one empty pixel
  const values = new Uint8Array([1, 1, 2, 1, 0, 2]);
  assert.equal(countryAt(values, 3, 2, 0), 2);
  assert.equal(countryAt(values, 3, 1, 1), 0);
  assert.equal(countryAt(values, 3, -1, 0), 0);
  assert.equal(isBorder(values, 3, 0), false);
  assert.equal(isBorder(values, 3, 2), true);       // left neighbour is another country
  const buf = paintCountries(values, 3, 2, (v) => (v === 1 ? [1, 2, 3] : [9, 9, 9]));
  assert.equal(buf[4 * 4 + 3], 0);                   // empty pixel transparent
  assert.deepEqual([...buf.slice(0, 4)], [1, 2, 3, 255]);
  assert.deepEqual([...buf.slice(5 * 4, 5 * 4 + 3)], [70, 70, 70]);   // border: its left neighbour has no country
  assert.deepEqual(darker([100, 200, 0]), [72, 144, 0]);
});

test("what happens to a country", () => {
  const kept = new Set([0, 6]), osm = new Set(["CZ"]);
  assert.equal(countryStatus("CZ", 6, kept, osm), "osm");
  assert.equal(countryStatus("PL", 6, kept, osm), "original");
  assert.equal(countryStatus("BE", 1, kept, osm), "out");
  assert.equal(countryStatus("XX", null, kept, osm), "out");
  assert.ok(COUNTRY_COLOURS.osm && COUNTRY_COLOURS.original && COUNTRY_COLOURS.out);
});

test("step after a reload", () => {
  const ready = { disc: { verified: true }, analysis: {}, job: null, last_result: null };
  assert.equal(stepFor({ job: { kind: "build", state: "running" } }, "start"), "building");
  assert.equal(stepFor({ job: { kind: "open", state: "running" } }, "regions"), "disc");
  assert.equal(stepFor(ready, "save"), "save");
  assert.equal(stepFor({ disc: null, analysis: null, job: null }, "save"), "start");
  assert.equal(stepFor({ ...ready, job: { kind: "build", state: "done" }, last_result: {} }, "building"), "done");
  assert.equal(stepFor(ready, "done"), "regions");
});

test("steps walk in order", () => {
  assert.equal(next("regions"), "save");
  assert.equal(prev("regions"), "disc");
  assert.equal(next("done"), "done");
  assert.equal(STEPS.length, 6);
});

test("requests carry only known keys", () => {
  const b = buildRequest([3, 0], { ...DEFAULT_OPTIONS, verify: false, osm: ["FR"] }, { dir: "/x", name: "a.iso" },
    [...regions, { id: 3, countries: ["LU"], tiles: 3 }]);
  assert.deepEqual(b.regions, [0, 3]);
  assert.equal(b.source, "osm");
  assert.deepEqual(b.keep_original, ["AN", "LU", "MO"]);
  assert.deepEqual(Object.keys(b.options).sort(), ["deep_check", "gdb", "keep_trailing", "lit", "verify"]);
  assert.deepEqual([b.options.gdb, b.options.lit, b.options.deep_check, b.options.verify], [true, true, false, false]);
});

test("strings", () => {
  assert.equal(t("errors.not_iso"), "This file is not a disc image.");
  assert.equal(t("no.such.key"), "[no.such.key]");
  assert.equal(fill("{a} and {b}", { a: 1 }), "1 and {b}");
});

test("OpenStreetMap: readiness, download step", () => {
  const plan = { available: true, regions: [3], missing: 0, countries: ["LU"] };
  assert.equal(osmReady(plan, [3], null), true);
  assert.equal(osmReady(plan, [1, 3], null), false);                  // plan of another selection
  assert.equal(osmReady({ ...plan, missing: 1 }, [3], null), false);
  assert.equal(osmReady(plan, [3], { kind: "download", state: "running" }), false);
  assert.equal(osmReady({ ...plan, available: false }, [3], null), false);
  assert.equal(osmReady(null, [3], null), false);
  const server = { disc: { verified: true }, analysis: {}, job: { kind: "download", state: "running" } };
  assert.equal(stepFor(server, "save"), "regions");
});

test("OpenStreetMap: whole disc by default, chosen countries, regions left out", () => {
  const out = { dir: "/tmp", name: "a.iso" };
  assert.deepEqual(keptRegions(null, regions), [0, 1, 6]);           // nothing chosen yet: every region
  assert.deepEqual(keptRegions([], regions), [0, 1, 6]);
  assert.deepEqual(keptRegions([6, 1], regions), [1, 6]);
  assert.equal(wholeDisc(null, regions), true);
  assert.equal(wholeDisc([6], regions), false);
  // CZ rebuilt; FR is of a region left out and drops out of the request
  const opts = { ...DEFAULT_OPTIONS, osm: ["FR", "CZ"] };
  assert.deepEqual(osmCountries([6], opts, regions), ["CZ"]);
  assert.deepEqual(osmCountries(null, opts, regions), ["CZ", "FR"]);
  assert.deepEqual(keptOriginal([6], opts, regions), ["HU", "PL", "RO", "SK"]);
  assert.deepEqual(keptOriginal([6], { ...DEFAULT_OPTIONS, osm: undefined }, regions), ["CZ", "HU", "PL", "RO", "SK"]);
  assert.deepEqual(osmPlanRequest([6, 1], opts, regions), { regions: [1, 6], keep_original: ["BE", "HU", "PL", "RO", "SK"] });
  assert.deepEqual(osmPlanRequest(null, opts, regions).regions, [0, 1, 6]);
  assert.deepEqual(buildRequest([6], opts, out, regions).keep_original, ["HU", "PL", "RO", "SK"]);
  assert.deepEqual(toggleCode(["HU"], "CZ"), ["CZ", "HU"]);
  assert.deepEqual(toggleCode(["CZ", "HU"], "CZ"), ["HU"]);
  assert.deepEqual(toggleCode(undefined, "CZ"), ["CZ"]);
  const plan = { available: true, regions: [6], missing: 0, countries: ["CZ"], keep_original: ["HU", "PL"] };
  assert.equal(osmReady(plan, [6], null, ["HU", "PL"]), true);
  assert.equal(osmReady(plan, [6], null, ["HU"]), false);              // plan of another choice
  assert.equal(osmReady({ ...plan, countries: [] }, [6], null, ["HU", "PL"]), false);
  assert.deepEqual(nameCodes([0, 6], regions, ["CZ", "MO"]), ["CZ", "MO"]);
});

// -- a running build's progress (the backend's state, ntg1/progress.py) -------------------------
import { jobProgress, stageRows, memoryInfo, osmSeconds, STALE_AFTER_S } from "../js/state.js";

const backend = {
  percent: 32.8, eta_s: 9585, age_s: 5, stage: "roads from OSM",
  memory: { own: 2.8e9, workers: 20.8e9, worker_count: 11, free: 24.4e9 }, peak_memory: 26.9e9,
  stages: [
    { key: "renumber", label: "renumbering the kept regions", planned: true, estimate_s: 120, done: 185, total: 185, fraction: 1, seconds: 21, finished: true },
    { key: "cut", label: "cutting the extracts", planned: true, estimate_s: 2439, done: 0, total: null, fraction: 1, seconds: 0, finished: true },
    { key: "roads", label: "roads from OSM", planned: true, estimate_s: 4770, done: 222, total: 250, fraction: 0.888, seconds: 1104, finished: false },
    { key: "split", label: "split lines", planned: false, estimate_s: 0, done: 0, total: null, fraction: 0, seconds: 0, finished: false },
    { key: "input", label: "tile input and level 2", planned: true, estimate_s: 7750, done: 0, total: null, fraction: 0, seconds: 0, finished: false },
  ],
};

test("job progress: the backend's numbers when it sends them", () => {
  const job = { state: "running", fraction: 0.1, elapsed_s: 5700, eta_s: 99, backend };
  const p = jobProgress(job);
  assert.ok(Math.abs(p.fraction - 0.328) < 1e-12);
  assert.equal(p.eta_s, 9580);                       // counted on since the backend wrote
  assert.equal(p.elapsed_s, 5700);
  assert.equal(p.detailed, true);
  assert.equal(p.stale, false);
  assert.equal(jobProgress({ ...job, backend: { ...backend, age_s: STALE_AFTER_S } }).stale, true);
  assert.equal(jobProgress({ ...job, backend: { ...backend, eta_s: null } }).eta_s, null);
  const plain = jobProgress({ state: "running", fraction: 0.1, elapsed_s: 7, eta_s: 99, backend: null });
  assert.deepEqual([plain.fraction, plain.eta_s, plain.detailed], [0.1, 99, false]);
  assert.equal(jobProgress({ ...job, state: "done" }).detailed, false);
});

test("stage rows", () => {
  const s = stageRows(backend);
  assert.deepEqual(s.rows.map((r) => r.key), ["renumber", "cut", "roads", "input"]);   // planned only
  assert.deepEqual(s.rows.map((r) => r.status), ["done", "done", "running", "waiting"]);
  assert.deepEqual(s.rows.map((r) => r.reused), [false, true, false, false]);
  assert.equal(s.index, 2);
  assert.equal(s.count, 4);
  assert.equal(s.current.unit, "tiles");
  assert.deepEqual([s.current.done, s.current.total], [222, 250]);
  assert.deepEqual(s.rows.map((r) => r.seconds), [21, 0, 1109, 0]);      // the running one counted on
  // between stages: the first one not done
  const between = stageRows({ ...backend, stage: "cutting the extracts" });
  assert.equal(between.current.key, "roads");
  assert.equal(stageRows(null).count, 0);
});

test("memory", () => {
  const m = memoryInfo(backend);
  assert.equal(m.used, 23.6e9);
  assert.equal(m.count, 11);
  assert.equal(m.peak, 26.9e9);
  assert.equal(m.low, false);
  assert.ok(Math.abs(m.share - 23.6 / 48) < 1e-9);
  assert.equal(memoryInfo({ ...backend, memory: { ...backend.memory, free: 0.5e9 } }).low, true);
  assert.equal(memoryInfo({ ...backend, memory: { own: null } }), null);
  assert.equal(memoryInfo(null), null);
});

test("build time of a plan", () => {
  assert.equal(osmSeconds({ minutes_rough: 10 }), 600);
  assert.equal(osmSeconds({ minutes_rough: 10, seconds_estimate: 1234 }), 1234);
  assert.equal(osmSeconds(null), null);
});
