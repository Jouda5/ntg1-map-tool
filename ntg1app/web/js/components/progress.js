// A progress card for a job: overall bar, phase, elapsed and time left.
import { h } from "../dom.js";
import { t, has } from "../i18n.js";
import { duration, percent } from "../format.js";

export function progressCard(job, prefix, extra) {
  const key = prefix + ".phase_" + job.phase;
  const phase = has(key) ? t(key) : job.phase;
  const f = job.fraction || 0;
  const times = [t("build.elapsed", { time: duration(job.elapsed_s) })];
  if (job.eta_s !== null && job.eta_s !== undefined) times.push(t("build.left", { time: duration(job.eta_s) }));
  return h("div", { class: "card progress-card" },
    h("div", { class: "phase-row" },
      h("strong", {}, phase),
      h("span", { class: "muted" }, " (" + (job.phase_index + 1) + "/" + job.phase_count + ")"),
      h("span", { class: "pct" }, percent(f))),
    h("div", { class: "bar", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": "100",
               "aria-valuenow": String(Math.round(f * 100)) },
      h("div", { class: "fill", style: { width: (f * 100).toFixed(1) + "%" } })),
    h("p", { class: "muted small", "aria-live": "polite" }, times.join(" · ")),
    h("p", { class: "adv muted small mono" }, job.message || ""),
    extra || null);
}

export function logBox(lines) {
  return h("details", { class: "adv log" }, h("summary", {}, t("build.log")),
    h("pre", {}, (lines || []).join("\n")));
}
