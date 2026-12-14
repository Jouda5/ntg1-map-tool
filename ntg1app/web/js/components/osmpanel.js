// The map-data choice (original or OpenStreetMap) and, for OpenStreetMap, what the
// chosen regions need: countries, extract files, downloads, rough time and memory.
import { h } from "../dom.js";
import { t } from "../i18n.js";
import { bytes, duration } from "../format.js";
import { osmSeconds } from "../state.js";

export function sourceChoice(source, available, onChange) {
  const card = (value, title, text, disabled) => h("label", { class: "source-card" + (source === value ? " chosen" : "") + (disabled ? " disabled" : "") },
    h("input", { type: "radio", name: "map-source", value, checked: source === value, disabled,
                 onchange: () => onChange(value) }),
    h("span", {}, h("strong", {}, title), h("span", { class: "muted small block" }, text)));
  return h("fieldset", { class: "source-choice" },
    h("legend", { class: "small-heading" }, t("osm.sourceHeading")),
    card("original", t("osm.originalTitle"), t("osm.originalText"), false),
    card("osm", t("osm.osmTitle"), available ? t("osm.osmText") : t("osm.unavailable"), !available));
}

// One row per country of the chosen regions: rebuilt from OpenStreetMap (checked) or kept
// with the disc's own data; whether it was built this way before.
function countryRows(plan, names, toggle) {
  return h("ul", { class: "osm-countries small" }, plan.region_countries.map((c) => h("li", {},
    h("label", { class: "check" },
      h("input", { type: "checkbox", checked: c.osm, onchange: () => toggle(c.code) }), " ",
      h("span", {}, names[c.code] || c.code), " ",
      h("span", { class: "muted" }, t("osm.countryTiles", { n: c.tiles })), " ",
      c.osm ? h("span", { class: "badge " + (c.tried ? "ok" : "warn") }, t(c.tried ? "osm.tried" : "osm.notTried"))
        : h("span", { class: "muted" }, t("osm.keptOriginal"))))));
}

// plan: /api/osm/plan or null; job: the current job; actions: {download, cancel, reveal, toggleCountry}
export function osmPanel(plan, pending, error, job, names, memory, actions) {
  if (error) return h("div", { class: "osm-panel" }, h("p", { class: "error" }, error));
  if (!plan) return h("div", { class: "osm-panel" }, h("p", { class: "muted" }, pending ? t("regions.meterPending") : ""));
  const downloading = job && job.kind === "download" && job.state === "running" ? job : null;
  const failed = job && job.kind === "download" && job.state === "error" ? job : null;
  const ready = plan.extracts.length - plan.missing;
  const items = plan.extracts.map((e) => h("li", { class: e.present ? "" : "missing" },
    h("span", { class: "badge " + (e.present ? "ok" : "warn") }, e.present ? "✓" : "↓"), " ",
    h("span", { class: "mono" }, e.name), " ",
    h("span", { class: "muted small" }, e.present ? bytes(e.bytes) : t("osm.toDownload"))));
  const warnings = [];
  if (!plan.countries.length) warnings.push(h("li", {}, t("osm.noCountries")));
  if (plan.countries.length && !plan.tested) {
    warnings.push(h("li", {}, t("osm.untested", { list: plan.untried.map((c) => names[c] || c).join(", ") })));
  }
  if (plan.countries.length) {
    warnings.push(h("li", {}, t(plan.estimate_measured ? "osm.timeMeasured" : "osm.time", { time: duration(osmSeconds(plan)) })));
  }
  if (plan.countries.length && plan.work_free_bytes != null && plan.work_free_bytes < plan.work_bytes) {
    warnings.push(h("li", {}, t("osm.space", { need: bytes(plan.work_bytes, 0), free: bytes(plan.work_free_bytes, 0) })));
  }
  if (memory && memory < plan.memory_wanted_bytes) {
    warnings.push(h("li", {}, t("osm.memory", { memory: bytes(memory, 0), wanted: bytes(plan.memory_wanted_bytes, 0) })));
  }
  return h("div", { class: "osm-panel" },
    h("h2", { class: "small-heading" }, t("osm.panelHeading")),
    h("p", { class: "small" }, t("osm.countriesHint"), " ",
      h("button", { type: "button", class: "link small", onclick: () => actions.setCountries(true) }, t("regions.all")), " · ",
      h("button", { type: "button", class: "link small", onclick: () => actions.setCountries(false) }, t("regions.none"))),
    countryRows(plan, names, actions.toggleCountry),
    h("p", { class: "small" }, t("osm.files", { ready, n: plan.extracts.length })),
    h("ul", { class: "extracts small" }, items),
    downloading ? h("div", { class: "download" },
      h("p", { class: "small" }, t("osm.downloading", { what: downloading.message || "" })),
      h("div", { class: "bar" }, h("div", { class: "fill", style: { width: ((downloading.total ? downloading.done / downloading.total : 0) * 100).toFixed(1) + "%" } })),
      h("p", { class: "muted small" }, bytes(downloading.done) + (downloading.total ? " / " + bytes(downloading.total) : "")),
      h("button", { type: "button", class: "secondary small", disabled: downloading.cancel_requested, onclick: actions.cancel }, t("app.cancel")))
      : plan.missing ? h("div", {},
        h("button", { type: "button", class: "primary small", onclick: actions.download }, t("osm.download", { n: plan.missing })),
        h("p", { class: "muted small" }, t("osm.downloadNote"))) : null,
    failed ? h("p", { class: "error small" }, actions.errorText(failed.error)) : null,
    h("p", { class: "adv muted small" }, t("osm.folder") + ": ", h("span", { class: "mono" }, plan.folder), " ",
      h("button", { type: "button", class: "link small", onclick: actions.reveal }, t("about.open"))),
    h("ul", { class: "warn-text small osm-warnings" }, warnings),
    h("p", { class: "muted small" }, t("osm.attribution")));
}
