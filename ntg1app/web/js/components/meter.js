// The size meter: the estimated size of the new disc (the original data of the kept
// regions plus what the countries rebuilt from OpenStreetMap add) against a DVD.
import { h } from "../dom.js";
import { t } from "../i18n.js";
import { bytes } from "../format.js";

// size: the plan's size estimate (osm.size) or null; pending: a newer one is on its way
export function meter(size, pending, error) {
  if (!size) {
    return h("div", { class: "meter" }, h("p", { class: "muted" }, error ? error : t("regions.meterPending")));
  }
  const over = size.iso_bytes > size.capacity_bytes;
  const f = Math.min(1, size.iso_bytes / size.capacity_bytes);
  return h("div", { class: "meter" + (pending ? " pending" : "") + (over ? " over" : "") },
    h("p", { class: "meter-size" }, h("strong", {}, t("regions.meterLabel", { size: bytes(size.iso_bytes) })),
      pending ? h("span", { class: "spinner", "aria-label": t("regions.meterPending") }) : null),
    h("div", { class: "bar", role: "meter", "aria-valuemin": "0", "aria-valuemax": String(size.capacity_bytes),
               "aria-valuenow": String(size.iso_bytes) },
      h("div", { class: "fill", style: { width: (f * 100).toFixed(1) + "%" } })),
    h("p", { class: "muted small", title: size.growth_bytes > 0 ? t("regions.growthNote") : null },
      t("regions.meterOf", { capacity: bytes(size.capacity_bytes) }),
      size.growth_bytes > 0 ? " · " + t("regions.meterGrowth", { growth: bytes(size.growth_bytes) }) : ""),
    over ? h("p", { class: "warn-text small" }, t("regions.tooBig", { over: bytes(size.iso_bytes - size.capacity_bytes) })) : null,
    size.growth_bytes > 0 ? h("p", { class: "muted small growth-note" }, t("regions.growthNote")) : null);
}
