// The size meter: estimated size of the new disc against the DVD capacity.
import { h } from "../dom.js";
import { t } from "../i18n.js";
import { bytes, number } from "../format.js";

export function meter(est, selectionEmpty, osm) {
  if (selectionEmpty) return h("div", { class: "meter" }, h("p", { class: "muted" }, t("regions.noneSelected")));
  const d = est.data;
  if (!d) {
    return h("div", { class: "meter" }, h("p", { class: "muted" },
      est.error ? est.error : t("regions.meterPending")));
  }
  const f = Math.min(1, d.iso_bytes / d.capacity_bytes);
  return h("div", { class: "meter" + (est.pending ? " pending" : "") },
    h("p", { class: "meter-size" }, h("strong", {}, t("regions.meterLabel", { size: bytes(d.iso_bytes) })),
      est.pending ? h("span", { class: "spinner", "aria-label": t("regions.meterPending") }) : null),
    h("div", { class: "bar", role: "meter", "aria-valuemin": "0", "aria-valuemax": String(d.capacity_bytes),
               "aria-valuenow": String(d.iso_bytes) },
      h("div", { class: "fill", style: { width: (f * 100).toFixed(1) + "%" } })),
    h("p", { class: "muted small" }, t("regions.meterOf", { capacity: bytes(d.capacity_bytes) }),
      d.everything ? "" : " · " + t("regions.meterSaved", { saved: bytes(d.source_bytes - d.iso_bytes) })),
    h("p", { class: "small" }, t("regions.meterSummary", { countries: d.countries.length, tiles: number(d.tiles) })),
    d.everything && !osm ? h("p", { class: "note" }, t("regions.everything")) : null,
    osm ? h("p", { class: "muted small" }, t("osm.sizeNote")) : null,
    h("p", { class: "adv muted small" }, number(d.blocks) + " " + t("regions.colBlocks") +
      (d.gdb ? " · GDB " + number(d.gdb.layer0_blanked) + " + " + number(d.gdb.layer1_blanked) + " tiles blank" : "")));
}
