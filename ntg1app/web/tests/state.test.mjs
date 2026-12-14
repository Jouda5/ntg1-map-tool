import { test } from "node:test";
import assert from "node:assert/strict";
import {
  toggleRegion, selectAll, regionTitle, nameCodes, regionOfPixel, isBorder, paint, stepFor,
  estimateRequest, buildRequest, DEFAULT_OPTIONS, regionOfCountry, osmReady, isOsm,
  keptOriginal, osmPlanRequest, toggleOriginal,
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
  // 3 x 2 image: countries 1 (region 0) and 2 (region 1), one empty pixel
  const values = new Uint8Array([1, 1, 2, 1, 0, 2]);
  const cr = regionOfCountry([{ index: 1, region: 0 }, { index: 2, region: 1 }]);
  assert.equal(regionOfPixel(values, 3, 2, 0, cr), 1);
  assert.equal(regionOfPixel(values, 3, 1, 1, cr), null);
  assert.equal(regionOfPixel(values, 3, -1, 0, cr), null);
  assert.equal(isBorder(values, 3, 0), false);
  assert.equal(isBorder(values, 3, 2), true);       // left neighbour is another country
  const buf = paint(values, 3, 2, cr, [0], null, null);
  assert.equal(buf[4 * 4 + 3], 0);                   // empty pixel transparent
  assert.deepEqual([...buf.slice(0, 3)], [31, 119, 180]);   // region 0 selected
  const unsel = paint(values, 3, 2, cr, [], null, null);
  assert.deepEqual([...unsel.slice(0, 3)], [208, 208, 208]);
  const hov = paint(values, 3, 2, cr, [0], 0, null);
  assert.ok(hov[0] < 31 && hov[2] < 180);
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
  assert.deepEqual(Object.keys(estimateRequest([3, 0], DEFAULT_OPTIONS)).sort(),
    ["coverage", "gdb", "keep_trailing", "lit", "regions"]);
  const b = buildRequest([3, 0], { ...DEFAULT_OPTIONS, verify: false, deep_check: true }, { dir: "/x", name: "a.iso" });
  assert.deepEqual(b.regions, [0, 3]);
  assert.equal(b.options.deep_check, false);
  assert.deepEqual(Object.keys(b.options).sort(), ["deep_check", "gdb", "keep_trailing", "lit", "verify"]);
});

test("strings", () => {
  assert.equal(t("errors.not_iso"), "This file is not a disc image.");
  assert.equal(t("no.such.key"), "[no.such.key]");
  assert.equal(fill("{a} and {b}", { a: 1 }), "1 and {b}");
});

test("OpenStreetMap source: build request, readiness, download step", () => {
  const out = { dir: "/tmp", name: "a.iso" };
  const orig = buildRequest([3], { ...DEFAULT_OPTIONS, gdb: false, deep_check: true }, out);
  assert.equal(orig.source, "original");
  assert.equal(orig.options.gdb, false);
  assert.equal(orig.options.deep_check, true);
  const osm = buildRequest([3], { ...DEFAULT_OPTIONS, source: "osm", gdb: false, lit: false, deep_check: true }, out);
  assert.equal(osm.source, "osm");
  assert.deepEqual([osm.options.gdb, osm.options.lit, osm.options.deep_check], [true, true, false]);
  assert.equal(isOsm(DEFAULT_OPTIONS), false);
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

test("OpenStreetMap source: some countries keep the original map", () => {
  const out = { dir: "/tmp", name: "a.iso" };
  // HU kept; FR is of a region no longer chosen and drops out of the request
  const opts = { ...DEFAULT_OPTIONS, source: "osm", keep_original: ["HU", "FR"] };
  assert.deepEqual(keptOriginal([6], opts, regions), ["HU"]);
  assert.deepEqual(keptOriginal([6], { ...DEFAULT_OPTIONS, keep_original: undefined }, regions), []);
  assert.deepEqual(osmPlanRequest([6, 1], opts, regions), { regions: [1, 6], keep_original: ["HU"] });
  assert.deepEqual(buildRequest([6], opts, out, regions).keep_original, ["HU"]);
  assert.equal("keep_original" in buildRequest([6], { ...opts, source: "original" }, out, regions), false);
  assert.deepEqual(toggleOriginal(["HU"], "CZ"), ["CZ", "HU"]);
  assert.deepEqual(toggleOriginal(["CZ", "HU"], "CZ"), ["HU"]);
  assert.deepEqual(toggleOriginal(undefined, "CZ"), ["CZ"]);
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
