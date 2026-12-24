// Step 3: the countries rebuilt from OpenStreetMap, on the map or in the list. The disc
// keeps every region of the original unless the user leaves some out to make room. The
// list is built once and updated in place, and the OpenStreetMap panel keeps showing its
// last plan while a new one is worked out, so the page does not jump while ticking.
import { h, replace } from "../dom.js";
import { t, lookup } from "../i18n.js";
import { createCountryMap } from "../components/countrymap.js";
import { meter } from "../components/meter.js";
import { osmPanel } from "../components/osmpanel.js";
import { COUNTRY_COLOURS, countryStatus, keptOriginal, keptRegions, osmCountries, osmPlanRequest, osmReady,
         regionTitle, selectAll, toggleCode, toggleRegion } from "../state.js";

const DEBOUNCE = 300;
// countries built from OSM before (osm.TRIED_COUNTRIES; the plan says it for the chosen ones)
const TRIED = new Set(["AB", "AN", "AU", "BA", "BE", "BG", "CH", "CS", "CZ", "DE", "DM", "EE", "FI", "FR", "GI", "GR",
                       "HR", "HU", "IR", "IT", "LI", "LT", "LU", "LV", "MK", "MO", "NL", "NO", "PL", "PO", "RO", "SI",
                       "SK", "SM", "SP", "SW", "UK", "VA"]);

export function mount(root, ctx) {
  const analysis = ctx.store.get().server.analysis;
  const regions = analysis.regions;
  const names = lookup("countries") || {};
  const nameOf = (c) => names[c] || c;
  const regionOf = new Map(analysis.countries.map((c) => [c.code, c.region]));
  const tilesOf = new Map(analysis.countries.map((c) => [c.code, c.tiles]));
  let planTimer = null;
  let osm = { plan: null, pending: false, error: null, seq: 0 };
  let makeRoom = keptRegions(ctx.store.get().selection, regions).length < regions.length;

  function statusOf(code, state = ctx.store.get()) {
    const kept = new Set(keptRegions(state.selection, regions));
    const chosen = new Set(osmCountries(state.selection, state.options, regions));
    return countryStatus(code, regionOf.get(code), kept, chosen);
  }

  function toggleOsm(code) {
    const s = ctx.store.get();
    if (statusOf(code, s) === "out") return;
    ctx.store.set({ options: { ...s.options, osm: toggleCode(osmCountries(s.selection, s.options, regions), code) } });
  }

  function toggleKept(id) {
    const s = ctx.store.get();
    const next = toggleRegion(keptRegions(s.selection, regions), id);
    if (next.length) ctx.store.set({ selection: next });       // at least one region stays
  }

  function setMakeRoom(on) {
    makeRoom = on;
    if (!on) ctx.store.set({ selection: selectAll(regions) });
    renderRoom(ctx.store.get());
  }

  const map = createCountryMap({
    analysis,
    colourOf: (code) => COUNTRY_COLOURS[code ? statusOf(code) : "out"],
    tipOf: (code) => nameOf(code) + " — " + t("regions.status_" + statusOf(code)),
    onClick: toggleOsm,
    onHover: (code) => highlight(code),
  });

  // -- the list: one group per region, one row per country; built once ----------------------
  const rows = new Map(), groups = new Map();
  const list = h("ul", { class: "country-list" }, regions.map((r) => {
    const x = regionTitle(r, names, 3);
    const box = h("input", { type: "checkbox", class: "room", id: "region-" + r.id, onchange: () => toggleKept(r.id) });
    const countries = h("ul", { class: "countries" }, r.countries.map((c) => {
      const input = h("input", { type: "checkbox", id: "country-" + c, onchange: () => toggleOsm(c) });
      const badge = h("span", { class: "badge small-badge" });
      const li = h("li", { class: "country-row", onmouseenter: () => map.setHover(c), onmouseleave: () => map.setHover(null) },
        input, h("label", { for: "country-" + c }, nameOf(c)), " ",
        h("span", { class: "muted small" }, t("osm.countryTiles", { n: tilesOf.get(c) || 0 })), " ", badge);
      rows.set(c, { li, input, badge });
      return li;
    }));
    const li = h("li", { class: "region-group" + (r.countries.length === 1 ? " single" : "") },
      h("div", { class: "region-head" }, box,
        h("label", { for: "region-" + r.id, class: "small-heading" }, x.more ? t("regions.countriesMore", { first: x.title, n: x.more }) : x.title),
        h("span", { class: "adv muted small" }, " #" + r.id)),
      countries);
    groups.set(r.id, { li, box });
    return li;
  }));

  const roomToggle = h("button", { type: "button", class: "link small", onclick: () => setMakeRoom(!makeRoom) });
  const roomNote = h("div", { class: "note small" },
    h("p", {}, t("regions.roomHint")),
    h("strong", {}, t("regions.noteHeading")),
    h("ul", {}, h("li", {}, t("regions.note1")), h("li", {}, t("regions.note2")), h("li", {}, t("regions.note3"))));
  const meterBox = h("div", { "aria-live": "polite" });
  const osmBox = h("div", { class: "osm-box", "aria-live": "polite" });
  const options = h("div", { class: "adv options" });
  const cont = h("button", { type: "button", class: "primary", onclick: () => ctx.go("save") }, t("app.continue") + " ›");
  const swatch = (k) => h("span", { class: "legend-item" },
    h("span", { class: "swatch", style: { background: "rgb(" + COUNTRY_COLOURS[k].join(",") + ")" } }), t("regions.legend_" + k));

  root.appendChild(h("section", { class: "view regions" },
    h("h1", {}, t("regions.heading")),
    h("p", { class: "lead" }, t("regions.intro")),
    h("div", { class: "regions-grid" },
      h("div", { class: "map-col" }, map.el,
        h("div", { class: "map-foot" },
          h("p", { class: "legend small" }, swatch("osm"), swatch("original"), swatch("out")),
          h("p", { class: "muted small" }, t("regions.mapHint"))),
        roomNote),
      h("div", { class: "list-col" },
        meterBox,
        h("div", { class: "list-head" },
          h("h2", { class: "small-heading" }, t("regions.listHeading")),
          h("div", {},
            h("button", { type: "button", class: "link small", onclick: () => ctx.store.set((s) => ({ options: { ...s.options, osm: [] } })) }, t("regions.none")),
            " · ", roomToggle)),
        list, osmBox)),
    options,
    h("div", { class: "nav-row" },
      h("button", { type: "button", class: "secondary", onclick: () => ctx.go("disc") }, "‹ " + t("app.back")), cont)));

  function highlight(code) {
    for (const [c, r] of rows) r.li.classList.toggle("hover", c === code);
  }

  function renderList(state) {
    const kept = new Set(keptRegions(state.selection, regions));
    for (const r of regions) {
      const g = groups.get(r.id);
      g.box.checked = kept.has(r.id);
      g.li.classList.toggle("left-out", !kept.has(r.id));
    }
    for (const [c, r] of rows) {
      const st = statusOf(c, state);
      r.input.checked = st === "osm";
      r.input.disabled = st === "out";
      r.li.classList.toggle("osm", st === "osm");
      r.badge.className = "badge small-badge " + (st === "osm" ? (TRIED.has(c) ? "ok" : "warn") : "none");
      r.badge.textContent = st === "osm" ? t(TRIED.has(c) ? "osm.tried" : "osm.notTried") : "";
    }
  }

  function renderRoom(state) {
    list.classList.toggle("make-room", makeRoom);
    roomNote.hidden = !makeRoom;
    roomToggle.textContent = makeRoom ? t("regions.keepAll") : t("regions.makeRoom");
    renderMeter(state);
  }

  function renderOptions(state) {
    const o = state.options;
    replace(options, h("h2", { class: "small-heading" }, t("regions.optionsHeading")),
      h("p", { class: "muted small" }, t("osm.optionsNote")),
      h("label", { class: "check" }, h("input", { type: "checkbox", checked: !o.keep_trailing,
        onchange: (e) => ctx.store.set((s) => ({ options: { ...s.options, keep_trailing: !e.target.checked } })) }),
        " ", t("regions.optTrailing")));
  }

  function renderMeter() {
    const size = osm.plan ? osm.plan.size : null;
    const box = meter(size, osm.pending, osm.error);
    if (size && size.iso_bytes > size.capacity_bytes && !makeRoom) {
      box.appendChild(h("p", {}, h("button", { type: "button", class: "secondary small", onclick: () => setMakeRoom(true) }, t("regions.makeRoom"))));
    }
    replace(meterBox, box);
  }

  function schedulePlan() {
    clearTimeout(planTimer);
    osm = { ...osm, pending: true, error: null };
    renderOsm(ctx.store.get());
    planTimer = setTimeout(runPlan, DEBOUNCE);
  }

  async function runPlan() {
    const seq = ++osm.seq;
    try {
      const s = ctx.store.get();
      const plan = await ctx.api.post("/api/osm/plan", osmPlanRequest(s.selection, s.options, regions));
      if (seq !== osm.seq) return;
      osm = { ...osm, plan, pending: false, error: null };
    } catch (e) {
      if (seq !== osm.seq) return;
      osm = { ...osm, pending: false, error: ctx.errorText(e) };
    }
    renderOsm(ctx.store.get());
    updateContinue(ctx.store.get());
  }

  async function download() {
    try {
      const s = ctx.store.get();
      const r = await ctx.api.post("/api/osm/download", osmPlanRequest(s.selection, s.options, regions));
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
    renderMeter(state);
    replace(osmBox, osmPanel(osm.plan, osm.pending, osm.error, state.job, names, state.server.app.memory_bytes,
      { download, cancel: cancelDownload, reveal, errorText: ctx.errorText }));
  }

  function updateContinue(state) {
    cont.disabled = osm.pending || !osmReady(osm.plan, keptRegions(state.selection, regions), state.job,
      keptOriginal(state.selection, state.options, regions));
  }

  function update(state, prev) {
    const first = !prev;
    if (first && !(state.selection && state.selection.length)) {
      ctx.store.set({ selection: selectAll(regions) });     // the whole disc, until regions are left out
      state = ctx.store.get();
    }
    const chosen = first || state.selection !== prev.selection || state.options.osm !== prev.options.osm;
    if (chosen) {
      renderList(state);
      map.redraw();
      schedulePlan();
    } else if (state.job !== prev.job) {
      const was = prev.job && prev.job.kind === "download" && prev.job.state === "running";
      const now = state.job && state.job.kind === "download" && state.job.state === "running";
      if (was && !now) schedulePlan();            // the download ended: which files are there now
      else renderOsm(state);
    }
    if (first || state.options !== prev.options) renderOptions(state);
    if (first) renderRoom(state);
    updateContinue(state);
  }

  return { update, unmount() { clearTimeout(planTimer); map.destroy(); } };
}
