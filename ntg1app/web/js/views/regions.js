// Step 3: choose regions on the map or in the list; the size meter follows.
import { h, replace } from "../dom.js";
import { t, lookup } from "../i18n.js";
import { bytes, number } from "../format.js";
import { createRegionMap } from "../components/regionmap.js";
import { meter } from "../components/meter.js";
import { REGION_COLOURS, estimateRequest, regionTitle, selectAll, toggleRegion } from "../state.js";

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
  let timer = null, hover = null;

  const map = createRegionMap({
    analysis, names, titleOf,
    onToggle: (id) => setSelection(toggleRegion(ctx.store.get().selection, id)),
    onHover: (id) => { hover = id; renderList(ctx.store.get()); },
  });
  const list = h("ul", { class: "region-list" });
  const meterBox = h("div", { "aria-live": "polite" });
  const options = h("div", { class: "adv options" });
  const legend = h("p", { class: "muted small", hidden: true }, t("regions.coverageLegend"));
  const cont = h("button", { type: "button", class: "primary", onclick: () => ctx.go("save") }, t("app.continue") + " ›");

  root.appendChild(h("section", { class: "view regions" },
    h("h1", {}, t("regions.heading")),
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
        list, meterBox)),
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
      box(t("regions.optGdb"), !!o.gdb, (v) => setOption("gdb", v)),
      box(t("regions.optLit"), !!o.lit, (v) => setOption("lit", v)),
      box(t("regions.optTrailing"), !o.keep_trailing, (v) => setOption("keep_trailing", !v)),
      box(t("regions.optCoverage"), !!o.coverage, (v) => setOption("coverage", v)));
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
    if (first || state.selection !== prev.selection || ["gdb", "keep_trailing", "coverage"].some((k) => state.options[k] !== prev.options[k])) {
      scheduleEstimate();
    }
    if (first || state.estimate !== prev.estimate || state.selection !== prev.selection) {
      replace(meterBox, meter(state.estimate, !state.selection.length));
    }
    legend.hidden = !state.options.coverage;
    cont.disabled = !state.selection.length;
  }

  return { update, unmount() { clearTimeout(timer); map.destroy(); } };
}
