// Step 3: choose regions on the map or in the list; the size meter follows.
import { h, replace } from "../dom.js";
import { t, lookup } from "../i18n.js";
import { bytes, number } from "../format.js";
import { createRegionMap } from "../components/regionmap.js";
import { meter } from "../components/meter.js";
import { sourceChoice, osmPanel } from "../components/osmpanel.js";
import { REGION_COLOURS, estimateRequest, isOsm, keptOriginal, osmPlanRequest, osmReady, regionTitle, selectAll, selectedCountries, toggleOriginal, toggleRegion } from "../state.js";

const DEBOUNCE = 400;

export function mount(root, ctx) {
  const analysis = ctx.store.get().server.analysis;
  const names = lookup("countries") || {};
  const titles = new Map(analysis.regions.map((r) => [r.id, regionTitle(r, names)]));
  const titleOf = (id) => {
    const x = titles.get(id);
    return x.more ? t("regions.countriesMore", { first: x.title, n: x.more }) : x.title;
  };
  const expanded = new Set();
  let timer = null, hover = null, planTimer = null;
  let osm = { plan: null, pending: false, error: null, seq: 0 };

  const map = createRegionMap({
    analysis, names, titleOf,
    onToggle: (id) => setSelection(toggleRegion(ctx.store.get().selection, id)),
    onHover: (id) => { hover = id; renderList(ctx.store.get()); },
  });
  const list = h("ul", { class: "region-list" });
  const meterBox = h("div", { "aria-live": "polite" });
  const sourceBox = h("div");
  const osmBox = h("div", { "aria-live": "polite" });
  const options = h("div", { class: "adv options" });
  const legend = h("p", { class: "muted small", hidden: true }, t("regions.coverageLegend"));
  const cont = h("button", { type: "button", class: "primary", onclick: () => ctx.go("save") }, t("app.continue") + " ›");

  root.appendChild(h("section", { class: "view regions" },
    h("h1", {}, t("regions.heading")),
    sourceBox,
    h("div", { class: "regions-grid" },
      h("div", { class: "map-col" }, map.el, legend,
        h("p", { class: "muted small" }, t("regions.mapHint")),
        h("div", { class: "note small" },
          h("strong", {}, t("regions.noteHeading")),
          h("ul", {}, h("li", {}, t("regions.note1")), h("li", {}, t("regions.note2")), h("li", {}, t("regions.note3"))))),
      h("div", { class: "list-col" },
        h("div", { class: "list-head" },
          h("h2", { class: "small-heading" }, t("regions.listHeading")),
          h("div", {},
            h("button", { type: "button", class: "secondary small", onclick: () => setSelection(selectAll(analysis.regions)) }, t("regions.all")),
            " ",
            h("button", { type: "button", class: "secondary small", onclick: () => setSelection([]) }, t("regions.none")))),
        list, meterBox, osmBox)),
    options,
    h("div", { class: "nav-row" },
      h("button", { type: "button", class: "secondary", onclick: () => ctx.go("disc") }, "‹ " + t("app.back")), cont)));

  function setSelection(selection) { ctx.store.set({ selection }); }
  function setOption(key, value) { ctx.store.set((s) => ({ options: { ...s.options, [key]: value } })); }

  function renderList(state) {
    const sel = new Set(state.selection);
    replace(list, analysis.regions.map((r) => {
      const x = titles.get(r.id);
      const id = "region-" + r.id;
      const open = expanded.has(r.id);
      return h("li", { class: "region-row" + (r.id === hover ? " hover" : ""),
                       onmouseenter: () => map.setHover(r.id), onmouseleave: () => map.setHover(null) },
        h("input", { type: "checkbox", id, checked: sel.has(r.id), onchange: () => setSelection(toggleRegion(ctx.store.get().selection, r.id)) }),
        h("span", { class: "swatch", style: { background: "rgb(" + colour(r.id) + ")" } }),
        h("label", { for: id },
          h("span", { class: "rtitle" }, open || !x.more ? x.all.join(", ") : x.title),
          x.more ? h("button", { type: "button", class: "link small", "aria-expanded": open ? "true" : "false",
                                 onclick: (e) => { e.preventDefault(); if (open) expanded.delete(r.id); else expanded.add(r.id); renderList(ctx.store.get()); } },
                     open ? t("regions.collapse") : t("regions.countriesMore", { first: "", n: x.more }).trim()) : null,
          h("span", { class: "adv muted small rmeta" }, "#" + r.id + " · " + number(r.tiles) + " " + t("regions.colTiles") + " · " + number(r.blocks) + " " + t("regions.colBlocks"))),
        h("span", { class: "rsize muted small" }, bytes(r.road_bytes)));
    }));
  }

  function renderOptions(state) {
    const o = state.options;
    const box = (label, checked, set) => h("label", { class: "check" },
      h("input", { type: "checkbox", checked, onchange: (e) => set(e.target.checked) }), " ", label);
    replace(options, h("h2", { class: "small-heading" }, t("regions.optionsHeading")),
      isOsm(o) ? h("p", { class: "muted small" }, t("osm.optionsNote")) : null,
      isOsm(o) ? null : box(t("regions.optGdb"), !!o.gdb, (v) => setOption("gdb", v)),
      isOsm(o) ? null : box(t("regions.optLit"), !!o.lit, (v) => setOption("lit", v)),
      box(t("regions.optTrailing"), !o.keep_trailing, (v) => setOption("keep_trailing", !v)),
      box(t("regions.optCoverage"), !!o.coverage, (v) => setOption("coverage", v)));
  }

  function renderSource(state) {
    replace(sourceBox, sourceChoice(state.options.source, !!state.server.app.osm_available, (v) => setOption("source", v)));
  }

  function schedulePlan() {
    clearTimeout(planTimer);
    const state = ctx.store.get();
    if (!isOsm(state.options) || !state.selection.length) {
      osm = { ...osm, plan: null, pending: false, error: null };
      renderOsm(state);
      return;
    }
    osm = { ...osm, pending: true, error: null };
    renderOsm(state);
    planTimer = setTimeout(runPlan, DEBOUNCE);
  }

  async function runPlan() {
    const seq = ++osm.seq;
    try {
      const s = ctx.store.get();
      const plan = await ctx.api.post("/api/osm/plan", osmPlanRequest(s.selection, s.options, analysis.regions));
      if (seq !== osm.seq) return;
      osm = { ...osm, plan, pending: false, error: null };
    } catch (e) {
      if (seq !== osm.seq) return;
      osm = { ...osm, plan: null, pending: false, error: ctx.errorText(e) };
    }
    renderOsm(ctx.store.get());
    updateContinue(ctx.store.get());
  }

  async function download() {
    try {
      const s = ctx.store.get();
      const r = await ctx.api.post("/api/osm/download", osmPlanRequest(s.selection, s.options, analysis.regions));
      ctx.store.set({ job: r.job });
      ctx.watchJob();
    } catch (e) {
      osm = { ...osm, error: ctx.errorText(e) };
      renderOsm(ctx.store.get());
    }
  }

  async function cancelDownload() {
    try { const r = await ctx.api.post("/api/job/cancel"); ctx.store.set({ job: r.job }); } catch (e) { /* polling shows it */ }
  }

  async function reveal() {
    if (!osm.plan) return;
    try { await ctx.api.post("/api/fs/reveal", { path: osm.plan.folder }); } catch (e) { osm = { ...osm, error: ctx.errorText(e) }; renderOsm(ctx.store.get()); }
  }

  function renderOsm(state) {
    if (!isOsm(state.options)) { replace(osmBox); return; }
    replace(osmBox, osmPanel(osm.pending ? null : osm.plan, osm.pending, osm.error, state.job, names,
      state.server.app.memory_bytes, { download, cancel: cancelDownload, reveal, errorText: ctx.errorText,
        toggleCountry: (code) => setOption("keep_original", toggleOriginal(ctx.store.get().options.keep_original, code)),
        // every country of the chosen regions rebuilt (true) or kept original (false)
        setCountries: (rebuild) => setOption("keep_original", rebuild ? [] : selectedCountries(ctx.store.get().selection, analysis.regions).sort()) }));
  }

  function updateContinue(state) {
    cont.disabled = !state.selection.length || (isOsm(state.options) &&
      !osmReady(osm.plan, state.selection, state.job, keptOriginal(state.selection, state.options, analysis.regions)));
  }

  function colour(id) { return REGION_COLOURS[id % REGION_COLOURS.length].join(","); }

  function scheduleEstimate() {
    clearTimeout(timer);
    const state = ctx.store.get();
    if (!state.selection.length) {
      ctx.store.set((s) => ({ estimate: { ...s.estimate, pending: false, data: null, error: null } }));
      map.setCoverage(null);
      return;
    }
    ctx.store.set((s) => ({ estimate: { ...s.estimate, pending: true, error: null } }));
    timer = setTimeout(runEstimate, DEBOUNCE);
  }

  async function runEstimate() {
    const state = ctx.store.get();
    const seq = state.estimate.seq + 1;
    ctx.store.set((s) => ({ estimate: { ...s.estimate, seq } }));
    try {
      const data = await ctx.api.post("/api/estimate", estimateRequest(state.selection, state.options));
      if (ctx.store.get().estimate.seq !== seq) return;
      ctx.store.set((s) => ({ estimate: { ...s.estimate, pending: false, data, error: null } }));
      map.setCoverage(state.options.coverage ? data.coverage_url : null);
    } catch (e) {
      if (ctx.store.get().estimate.seq !== seq) return;
      ctx.store.set((s) => ({ estimate: { ...s.estimate, pending: false, error: ctx.errorText(e) } }));
    }
  }

  function update(state, prev) {
    const first = !prev;
    if (first || state.selection !== prev.selection) {
      map.setSelection(state.selection);
      renderList(state);
    }
    if (first || state.options !== prev.options) renderOptions(state);
    if (first || state.options.source !== prev.options.source) renderSource(state);
    if (first || state.selection !== prev.selection || state.options.source !== prev.options.source ||
        state.options.keep_original !== prev.options.keep_original) schedulePlan();
    else if (state.job !== prev.job) {
      const was = prev.job && prev.job.kind === "download" && prev.job.state === "running";
      const now = state.job && state.job.kind === "download" && state.job.state === "running";
      if (was && !now) schedulePlan();            // the download ended: which files are there now
      else renderOsm(state);
    }
    if (first || state.selection !== prev.selection || ["gdb", "keep_trailing", "coverage"].some((k) => state.options[k] !== prev.options[k])) {
      scheduleEstimate();
    }
    if (first || state.estimate !== prev.estimate || state.selection !== prev.selection || state.options.source !== prev.options.source) {
      replace(meterBox, meter(state.estimate, !state.selection.length, isOsm(state.options)));
    }
    legend.hidden = !state.options.coverage;
    updateContinue(state);
  }

  return { update, unmount() { clearTimeout(timer); clearTimeout(planTimer); map.destroy(); } };
}
