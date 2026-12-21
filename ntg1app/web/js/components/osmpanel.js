// What the countries chosen for OpenStreetMap need: extract files, downloads, rough time,
// working space and memory.
import { h } from "../dom.js";
import { t } from "../i18n.js";
import { bytes, duration } from "../format.js";
import { osmSeconds } from "../state.js";

// "1.2 GB of 3.4 GB · 8.5 MB/s · about 4 min left": the job counts all the files together
export function downloadLine(job) {
  if (!job.total) return t("osm.downloadSizes");
  const parts = [t("osm.downloadOf", { done: bytes(job.done), total: bytes(job.total) })];
  const speed = job.elapsed_s > 2 && job.done ? job.done / job.elapsed_s : 0;
  if (speed) parts.push(t("osm.downloadSpeed", { speed: bytes(speed) }));
  parts.push(job.eta_s !== null && job.eta_s !== undefined ? t("osm.downloadLeft", { left: duration(job.eta_s) }) : t("osm.downloadEstimating"));
  return parts.join(" · ");
}

// plan: /api/osm/plan or null (the last one is shown while a newer one is on its way, so
// the page keeps its height); job: the current job; actions: {download, cancel, reveal, errorText}
export function osmPanel(plan, pending, error, job, names, memory, actions) {
  if (error) return h("div", { class: "osm-panel" }, h("p", { class: "error" }, error));
  if (!plan) return h("div", { class: "osm-panel" }, h("p", { class: "muted" }, pending ? t("regions.meterPending") : ""));
  if (!plan.countries.length) return h("div", { class: "osm-panel" }, h("p", { class: "warn-text small" }, t("osm.noCountries")));
  const downloading = job && job.kind === "download" && job.state === "running" ? job : null;
  const failed = job && job.kind === "download" && job.state === "error" ? job : null;
  const ready = plan.extracts.length - plan.missing;
  const items = plan.extracts.map((e) => h("li", { class: e.present ? "" : "missing" },
    h("span", { class: "badge " + (e.present ? "ok" : "warn") }, e.present ? "✓" : "↓"), " ",
    h("span", { class: "mono" }, e.name), " ",
    h("span", { class: "muted small" }, e.present ? bytes(e.bytes) : t("osm.toDownload"))));
  const warnings = [];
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
  return h("div", { class: "osm-panel" + (pending ? " pending" : "") },
    h("h2", { class: "small-heading" }, t("osm.panelHeading")),
    h("p", { class: "small" }, t("osm.files", { ready, n: plan.extracts.length })),
    h("ul", { class: "extracts small" }, items),
    downloading ? h("div", { class: "download" },
      h("p", { class: "small" }, t("osm.downloading", { what: downloading.message || "" })),
      h("div", { class: "bar" }, h("div", { class: "fill", style: { width: ((downloading.total ? downloading.done / downloading.total : 0) * 100).toFixed(1) + "%" } })),
      h("p", { class: "muted small" }, downloadLine(downloading)),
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
