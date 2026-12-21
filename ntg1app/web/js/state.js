// The UI state and pure helpers (no DOM; tested in Node).
import { STEPS } from "./steps.js";

// osm: the countries rebuilt from OpenStreetMap; every other country of the kept regions
// keeps the disc's own map data. The new disc keeps every region unless the user leaves
// some out to make room (selection).
export const DEFAULT_OPTIONS = { keep_trailing: true, verify: true, osm: [] };

// The map's colours: countries rebuilt from OpenStreetMap, countries that keep the original
// data, regions left out; the borders between countries.
export const COUNTRY_COLOURS = { osm: [40, 145, 75], original: [176, 194, 218], out: [236, 236, 236] };
export const BORDER = [70, 70, 70];

export function initialState() {
  return {
    server: null,           // the last /api/state
    step: "start",
    advanced: false,
    selection: null,        // region ids kept on the disc; null: all of them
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
// What happens to a country: "osm" (rebuilt), "original" (kept as on the disc) or "out"
// (its region left out, or a country without roads).
export function countryStatus(code, region, keptSet, osmSet) {
  if (region === null || region === undefined || !keptSet.has(region)) return "out";
  return osmSet.has(code) ? "osm" : "original";
}

export function countryAt(values, width, x, y) {
  if (x < 0 || y < 0 || x >= width) return 0;
  const v = values[y * width + x];
  return v === undefined ? 0 : v;
}

export function isBorder(values, width, i) {
  const v = values[i];
  if (!v) return false;
  const x = i % width;
  if (x > 0 && values[i - 1] !== v) return true;
  if (i >= width && values[i - width] !== v) return true;
  return false;
}

// Paint the country raster into an RGBA buffer: no data transparent, each country in
// colourOf(index) ([r, g, b]), borders where the country changes.
export function paintCountries(values, width, height, colourOf, out) {
  const n = width * height;
  const buf = out || new Uint8ClampedArray(n * 4);
  const cache = new Map();
  for (let i = 0; i < n; i++) {
    const v = values[i];
    const o = i * 4;
    if (!v) { buf[o + 3] = 0; continue; }
    let c;
    if (isBorder(values, width, i)) c = BORDER;
    else {
      c = cache.get(v);
      if (!c) { c = colourOf(v); cache.set(v, c); }
    }
    buf[o] = c[0]; buf[o + 1] = c[1]; buf[o + 2] = c[2]; buf[o + 3] = 255;
  }
  return buf;
}

export function darker(c, f = 0.72) {
  return c.map((x) => Math.round(x * f));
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
// The regions kept on the disc: the selection, or every region when none is made yet.
export function keptRegions(selection, regions) {
  return selection && selection.length ? [...selection].sort((a, b) => a - b) : selectAll(regions);
}

// Whether the disc keeps every region (nothing cut: the whole of Europe).
export function wholeDisc(selection, regions) {
  return keptRegions(selection, regions).length === regions.length;
}

// The countries rebuilt from OpenStreetMap: options.osm without countries of regions left out.
export function osmCountries(selection, options, regions) {
  const here = new Set(selectedCountries(keptRegions(selection, regions), regions));
  return (options.osm || []).filter((c) => here.has(c)).sort();
}

// The countries of the kept regions that keep the original data.
export function keptOriginal(selection, options, regions) {
  const osm = new Set(osmCountries(selection, options, regions));
  return selectedCountries(keptRegions(selection, regions), regions).filter((c) => !osm.has(c)).sort();
}

// The OpenStreetMap plan request.
export function osmPlanRequest(selection, options, regions) {
  return { regions: keptRegions(selection, regions), keep_original: keptOriginal(selection, options, regions) };
}

// A list of country codes with `code` switched on or off.
export function toggleCode(list, code) {
  const s = new Set(list || []);
  if (s.has(code)) s.delete(code); else s.add(code);
  return [...s].sort();
}

export function buildRequest(selection, options, output, regions) {
  return {
    ...osmPlanRequest(selection, options, regions),
    output_dir: output.dir, output_name: output.name,
    source: "osm",
    // the OSM build always cuts the map and destination entry to the kept regions, and has
    // no thorough check
    options: { gdb: true, lit: true, keep_trailing: options.keep_trailing, verify: options.verify, deep_check: false },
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
