// The UI state and pure helpers (no DOM; tested in Node).
import { STEPS } from "./steps.js";

// source: "original" (the disc's 2017 map data) or "osm" (the countries of the chosen
// regions rebuilt from OpenStreetMap, except those in keep_original, which keep the disc's
// own data)
export const DEFAULT_OPTIONS = {
  gdb: true, lit: true, keep_trailing: true, coverage: false, verify: true, deep_check: false,
  source: "original", keep_original: [],
};

// 16 region colours (distinct hues of similar weight, readable on light and dark).
export const REGION_COLOURS = [
  [31, 119, 180], [255, 127, 14], [44, 160, 44], [214, 39, 40], [148, 103, 189], [140, 86, 75],
  [227, 119, 194], [23, 190, 207], [188, 189, 34], [230, 85, 13], [173, 73, 74], [99, 121, 57],
  [206, 109, 189], [0, 128, 128], [57, 59, 121], [107, 110, 207],
];
export const UNSELECTED = [208, 208, 208];
export const BORDER = [70, 70, 70];

export function initialState() {
  return {
    server: null,           // the last /api/state
    step: "start",
    advanced: false,
    selection: [],          // region ids
    options: { ...DEFAULT_OPTIONS },
    estimate: { seq: 0, pending: false, data: null, error: null },
    output: { dir: "", name: "", nameTouched: false },
    job: null,
    offline: false,
    stopped: false,
  };
}

// -- selection -------------------------------------------------------------------------
export function toggleRegion(selection, id) {
  const s = new Set(selection);
  if (s.has(id)) s.delete(id); else s.add(id);
  return [...s].sort((a, b) => a - b);
}

export function selectAll(regions) {
  return regions.map((r) => r.id).sort((a, b) => a - b);
}

export function sameSelection(a, b) {
  if (a.length !== b.length) return false;
  const s = new Set(a);
  return b.every((x) => s.has(x));
}

export function selectedCountries(selection, regions) {
  const s = new Set(selection);
  const out = [];
  for (const r of regions) if (s.has(r.id)) out.push(...r.countries);
  return out;
}

// Country codes for the file name: kept countries, largest region first and within a
// region by tile count. With `only` (an OSM build of some countries) just those.
export function nameCodes(selection, regions, only) {
  const s = new Set(selection);
  const codes = regions.filter((r) => s.has(r.id))
    .sort((a, b) => b.tiles - a.tiles || a.id - b.id)
    .flatMap((r) => r.countries);
  if (!only) return codes;
  const o = new Set(only);
  return codes.filter((c) => o.has(c));
}

// A region's title: its countries by tile count (largest first; the backend sends them
// in that order); more than `max` -> "<largest> and N more".
export function regionTitle(region, names, max = 4) {
  const list = region.countries.map((c) => names[c] || c);
  if (list.length <= max) return { title: list.join(", "), more: 0, all: list };
  return { title: list[0], more: list.length - 1, all: list };
}

// -- preview map ------------------------------------------------------------------------
export function regionOfCountry(countries) {
  // country index (1..n) -> region id
  const out = new Map();
  for (const c of countries) out.set(c.index, c.region);
  return out;
}

export function regionOfPixel(values, width, x, y, countryRegion) {
  if (x < 0 || y < 0 || x >= width) return null;
  const v = values[y * width + x];
  if (v === undefined || v === 0) return null;
  const r = countryRegion.get(v);
  return r === undefined ? null : r;
}

export function isBorder(values, width, i) {
  const v = values[i];
  if (!v) return false;
  const x = i % width;
  if (x > 0 && values[i - 1] !== v) return true;
  if (i >= width && values[i - width] !== v) return true;
  return false;
}

// diagonal stripes, wide enough to survive the map being drawn at about a third of its size
export function hatch(i, width) {
  return ((i % width) + Math.floor(i / width)) % 18 < 6;
}

export function colourFor(region, selected, hovered) {
  let c = selected ? REGION_COLOURS[region % REGION_COLOURS.length] : UNSELECTED;
  if (hovered) c = c.map((x) => Math.round(x * 0.72));
  return c;
}

// Paint the country raster into an RGBA buffer: no data transparent, selected regions in
// colour, others grey, hovered region darker, borders where the country changes;
// coverage (optional, same size): value 2 = hatched.
export function paint(values, width, height, countryRegion, selected, hoverRegion, coverage, out) {
  const sel = new Set(selected);
  const n = width * height;
  const buf = out || new Uint8ClampedArray(n * 4);
  const cache = new Map();
  for (let i = 0; i < n; i++) {
    const v = values[i];
    const o = i * 4;
    if (!v) {
      if (coverage && coverage[i] === 2 && hatch(i, width)) {
        buf[o] = 120; buf[o + 1] = 120; buf[o + 2] = 120; buf[o + 3] = 160;
      } else {
        buf[o + 3] = 0;
      }
      continue;
    }
    let c;
    if (isBorder(values, width, i)) c = BORDER;
    else {
      const r = countryRegion.get(v);
      const key = v;
      c = cache.get(key);
      if (!c) {
        c = r === undefined ? UNSELECTED : colourFor(r, sel.has(r), r === hoverRegion);
        cache.set(key, c);
      }
      if (coverage && coverage[i] === 2 && hatch(i, width)) {
        c = [Math.round(c[0] * 0.45), Math.round(c[1] * 0.45), Math.round(c[2] * 0.45)];
      }
    }
    buf[o] = c[0]; buf[o + 1] = c[1]; buf[o + 2] = c[2]; buf[o + 3] = 255;
  }
  return buf;
}

// -- steps after a reload -----------------------------------------------------------------
// Which step to show for a server state, given the step the UI was on before.
export function stepFor(server, wanted) {
  const job = server && server.job;
  if (job && job.state === "running") {
    if (job.kind === "build") return "building";
    if (job.kind === "download") return "regions";
    return "disc";
  }
  const ready = !!(server && server.analysis && server.disc && server.disc.verified);
  if (wanted === "done") return server && server.last_result ? "done" : ready ? "regions" : "start";
  if (wanted === "building") {
    if (job && job.kind === "build" && job.state !== "running") return job.state === "done" ? "done" : "building";
    return ready ? "save" : "start";
  }
  if (wanted === "regions" || wanted === "save") return ready ? wanted : (server && server.disc ? "disc" : "start");
  if (STEPS.includes(wanted)) return wanted;
  return "start";
}

// -- requests ----------------------------------------------------------------------------
export function estimateRequest(selection, options) {
  return { regions: [...selection].sort((a, b) => a - b), gdb: options.gdb, lit: options.lit,
           keep_trailing: options.keep_trailing, coverage: options.coverage };
}

export function isOsm(options) {
  return options.source === "osm";
}

// The countries of the selection that keep the original data (keep_original, without
// countries of regions no longer chosen).
export function keptOriginal(selection, options, regions) {
  const here = new Set(selectedCountries(selection, regions));
  return (options.keep_original || []).filter((c) => here.has(c)).sort();
}

// The OpenStreetMap plan request.
export function osmPlanRequest(selection, options, regions) {
  return { regions: [...selection].sort((a, b) => a - b), keep_original: keptOriginal(selection, options, regions) };
}

// keep_original with country `code` switched between OpenStreetMap and the original data.
export function toggleOriginal(keep, code) {
  const s = new Set(keep || []);
  if (s.has(code)) s.delete(code); else s.add(code);
  return [...s].sort();
}

export function buildRequest(selection, options, output, regions) {
  const osm = isOsm(options);
  const extra = osm && regions ? { keep_original: keptOriginal(selection, options, regions) } : {};
  return {
    ...extra,
    regions: [...selection].sort((a, b) => a - b),
    output_dir: output.dir, output_name: output.name,
    source: osm ? "osm" : "original",
    // the OSM build always cuts the map and destination entry, and has no thorough check
    options: { gdb: osm || options.gdb, lit: osm || options.lit, keep_trailing: options.keep_trailing,
               verify: options.verify, deep_check: !osm && options.verify && options.deep_check },
  };
}

// Whether the OSM build can start: a plan for this selection with every extract present
// and no download running.
export function osmReady(plan, selection, job, keep) {
  if (!plan || !plan.available) return false;
  if (job && job.kind === "download" && job.state === "running") return false;
  if (!plan.countries || !plan.countries.length) return false;
  if (keep && !sameSelection(plan.keep_original || [], keep)) return false;
  return sameSelection(plan.regions, selection) && plan.missing === 0;
}

// The build time of a plan, in seconds: the stages' estimates (this computer's measured
// speed where it has one), or the older rough rule.
export function osmSeconds(plan) {
  if (!plan) return null;
  if (typeof plan.seconds_estimate === "number") return plan.seconds_estimate;
  return plan.minutes_rough * 60;
}

// -- a running build's progress ------------------------------------------------------------

// The OpenStreetMap build reports its own state (ntg1/progress.py, as job.backend): the
// whole build's percentage from its stages' estimates, the time left, memory and the
// stages. Other jobs have the app's phases only.
export const STALE_AFTER_S = 300;       // the backend writes at least once a minute

export function jobProgress(job) {
  const b = job && job.backend;
  if (b && typeof b.percent === "number" && job.state === "running") {
    const age = b.age_s || 0;
    const eta = b.eta_s === null || b.eta_s === undefined ? null : Math.max(0, b.eta_s - age);
    return { fraction: Math.max(0, Math.min(1, b.percent / 100)), elapsed_s: job.elapsed_s, eta_s: eta,
             age_s: age, stale: age >= STALE_AFTER_S, detailed: true };
  }
  return { fraction: (job && job.fraction) || 0, elapsed_s: job ? job.elapsed_s : null,
           eta_s: job ? job.eta_s : null, age_s: 0, stale: false, detailed: false };
}

// What a stage counts (its done/total), for the text next to it; stages not listed show a
// percentage only.
export const STAGE_UNITS = {
  cut: "bytes", write: "bytes", verify: "bytes", roads: "tiles", input: "tiles", layout: "tiles",
  split: "splits", level2: "searches", level3: "searches", level4: "searches", entry: "countries", map: "layers",
};

// The planned stages as rows: {key, label, status: done|running|waiting, reused, fraction,
// done, total, unit, seconds, estimate_s}; plus the running one's place.
export function stageRows(backend) {
  const all = (backend && backend.stages) || [];
  const rows = all.filter((s) => s.planned).map((s) => {
    const current = !s.finished && backend.stage === s.label;
    const status = s.finished ? "done" : current || s.seconds > 0 ? "running" : "waiting";
    return { key: s.key, label: s.label, status, current,
             reused: !!s.finished && (s.seconds || 0) < 1 && (s.estimate_s || 0) >= 1,
             fraction: s.finished ? 1 : s.fraction || 0, done: s.done, total: s.total,
             unit: STAGE_UNITS[s.key] || null, estimate_s: s.estimate_s || 0,
             // a running stage's time counts on since the backend wrote it
             seconds: (s.seconds || 0) + (status === "running" ? backend.age_s || 0 : 0) };
  });
  let index = rows.findIndex((r) => r.current);
  if (index < 0) index = rows.findIndex((r) => r.status !== "done");
  return { rows, index, count: rows.length, current: index >= 0 ? rows[index] : null };
}

// Memory as shown: in use (the build and its workers), free, the peak, and whether the
// computer is running short. Null when the backend sends none.
export function memoryInfo(backend) {
  const m = backend && backend.memory;
  if (!m || m.own === null || m.own === undefined) return null;
  const used = (m.own || 0) + (m.workers || 0);
  const free = m.free === null || m.free === undefined ? null : m.free;
  return { used, own: m.own, workers: m.workers || 0, count: m.worker_count || 0, free,
           peak: Math.max(backend.peak_memory || 0, used),
           share: free === null ? null : used / Math.max(1, used + free),
           low: free !== null && free < Math.max(1e9, 0.05 * (used + free)) };
}
