// Step 6: the result, and what to do next.
import { h } from "../dom.js";
import { t, lookup } from "../i18n.js";
import { bytes, duration } from "../format.js";
import { stageLabel } from "../components/progress.js";

export function mount(root, ctx) {
  const state = ctx.store.get();
  const r = state.server.last_result || (state.job && state.job.result);
  if (!r) {
    root.appendChild(h("section", { class: "view done" }, h("h1", {}, t("done.heading")), h("p", {}, t("app.loading"))));
    ctx.refresh().then((s) => { if (!s.last_result) ctx.go("regions"); });
    return {};
  }
  const names = lookup("countries") || {};
  const regions = state.server.analysis ? state.server.analysis.regions : [];
  const rebuilt = r.countries.map((c) => names[c] || c);
  const original = (r.keep_original || []).length;
  const leftRegions = regions.length && r.regions ? regions.length - r.regions.length : 0;
  const status = h("p", { class: "error", "aria-live": "polite" });

  function saveReport() {
    const blob = new Blob([JSON.stringify(r, null, 2)], { type: "application/json" });
    const a = h("a", { href: URL.createObjectURL(blob), download: r.path.split(/[\\/]/).pop().replace(/\.iso$/i, "") + "-report.json" });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  root.appendChild(h("section", { class: "view done" },
    h("h1", {}, t("done.heading")),
    h("div", { class: "done-grid" },
      h("div", { class: "done-result" },
        h("div", { class: "card ok" },
          h("p", { class: "status-line" }, h("span", { class: "badge ok" }, "✓"), h("strong", { class: "mono" }, r.path)),
          h("p", {}, bytes(r.bytes)),
          h("p", {}, r.checked ? t("done.checked", { n: r.verified_files }) : t("done.notChecked")),
          r.seconds && r.seconds.total ? h("p", {}, t("done.took", { time: duration(r.seconds.total) })) : null,
          r.peak_memory ? h("p", { class: "muted small" }, t("done.peak", { peak: bytes(r.peak_memory) })) : null,
          h("p", {}, t("done.rebuilt", { list: rebuilt.join(", ") })),
          h("p", {}, t("done.original", { n: original })),
          h("p", {}, leftRegions ? t("done.leftRegions", { n: leftRegions }) : t("done.leftNone"))),
        h("div", { class: "actions left" },
          h("button", { type: "button", class: "secondary", onclick: async () => {
            try { await ctx.api.post("/api/fs/reveal", { path: r.path }); } catch (e) { status.textContent = ctx.errorText(e); }
          } }, t("done.reveal")),
          h("button", { type: "button", class: "secondary", onclick: saveReport }, t("done.report")),
          h("button", { type: "button", class: "primary", onclick: () => ctx.go("regions") }, t("done.another"))),
        status,
        r.source === "osm" ? h("div", { class: "card warn" },
          h("h2", { class: "small-heading" }, t("done.osmHeading")),
          h("p", {}, t("done.osmAttribution")), h("p", {}, t("done.osmShare"))) : null,
        h("div", { class: "adv card" },
          h("p", {}, h("strong", {}, t("done.sha") + ": "), h("span", { class: "mono" }, r.sha256)),
          h("p", {}, h("strong", {}, t("done.command") + ":")), h("pre", {}, r.command),
          r.deep ? h("div", {}, h("p", {}, h("strong", {}, t("done.deep") + ":")), h("pre", {}, JSON.stringify(r.deep, null, 1))) : null,
          h("p", {}, h("strong", {}, t("done.seconds") + ": "),
            Object.entries(r.seconds || {}).map(([k, v]) => k + " " + duration(v)).join(", ")),
          r.stages && r.stages.length ? h("ul", { class: "speed-list small" }, r.stages.map((s) => h("li", {},
            h("span", {}, stageLabel(s)),
            h("span", { class: "muted" }, s.reused ? t("build.stageReused") : duration(s.seconds))))) : null,
          r.log_path ? h("p", {}, h("strong", {}, t("done.log") + ": "), h("span", { class: "mono" }, r.log_path)) : null)),
      h("div", { class: "done-guide" },
        h("div", { class: "card" },
          h("h2", { class: "small-heading" }, t("done.nextHeading")),
          h("ul", {}, h("li", {}, t("done.next1")), h("li", {}, t("done.next2")), h("li", {}, t("done.next3")),
            h("li", { class: "warn-text" }, t("done.next4")))),
        h("div", { class: "card" },
          h("h2", { class: "small-heading" }, t("done.carHeading")),
          h("ol", {}, h("li", {}, t("done.car1")), h("li", {}, t("done.car2")), h("li", {}, t("done.car3")), h("li", {}, t("done.car4"))),
          h("p", { class: "muted small" }, t("done.guide")))))));
  return {};
}
