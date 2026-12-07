// A progress card for a job: overall bar, the step, elapsed and time left, when it will be
// ready. For the OpenStreetMap build (the backend's own state, ntg1/progress.py) also the
// running step's count, memory, a warning when the build has gone quiet, and every step.
import { h } from "../dom.js";
import { t, has } from "../i18n.js";
import { bytes, duration, number, percent, finishAt } from "../format.js";
import { jobProgress, stageRows, memoryInfo } from "../state.js";

// <details> elements keep their open state across the re-render of every poll
const opened = { stages: false, log: false };

function keep(name, el) {
  if (opened[name]) el.setAttribute("open", "");
  el.addEventListener("toggle", () => { opened[name] = el.open; });
  return el;
}

function pct1(f) {
  const v = Math.max(0, Math.min(1, f || 0)) * 100;
  return (v >= 99.95 ? "100" : v.toFixed(1)) + " %";
}

export function stageLabel(row) {
  const key = "build.stage_" + row.key;
  return has(key) ? t(key) : row.label.charAt(0).toUpperCase() + row.label.slice(1);
}

export function countText(row) {
  if (!row.unit || !row.total) return "";
  if (row.unit === "bytes") return t("build.count_bytes", { done: bytes(row.done), total: bytes(row.total) });
  return t("build.count_" + row.unit, { done: number(row.done), total: number(row.total) });
}

function readyText(eta) {
  const at = finishAt(eta, new Date());
  if (!at) return null;
  if (at.day === 0) return t("build.readyToday", { time: at.time });
  if (at.day === 1) return t("build.readyTomorrow", { time: at.time });
  return t("build.readyLater", { time: at.time, day: t("build.weekdays").split(",")[at.weekday] });
}

function timesLine(p) {
  const times = [t("build.elapsed", { time: duration(p.elapsed_s) })];
  if (p.eta_s !== null && p.eta_s !== undefined) {
    times.push(t("build.left", { time: duration(p.eta_s) }));
    if (p.eta_s >= 120) times.push(readyText(p.eta_s));
  } else if (p.detailed) {
    times.push(t("build.leftUnknown"));
  }
  return h("p", { class: "times", "aria-live": "polite" }, times.filter(Boolean).join(" · "));
}

function memoryBlock(m) {
  if (!m) return null;
  const parts = [t("build.memory", { used: bytes(m.used) })];
  if (m.count) parts.push(t("build.memoryParts", { own: bytes(m.own), count: m.count, workers: bytes(m.workers) }));
  const tail = [];
  if (m.free !== null) tail.push(t("build.memoryFree", { free: bytes(m.free) }));
  if (m.peak) tail.push(t("build.memoryPeak", { peak: bytes(m.peak) }));
  return h("div", { class: "memory" },
    h("p", { class: "small" }, parts.join(" ") + (tail.length ? " · " + tail.join(" · ") : "")),
    m.share !== null ? h("div", { class: "bar thin" + (m.low ? " low" : ""), role: "meter",
                                  "aria-label": t("build.memory", { used: bytes(m.used) }),
                                  "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(Math.round(m.share * 100)) },
      h("div", { class: "fill", style: { width: (m.share * 100).toFixed(1) + "%" } })) : null,
    m.low ? h("p", { class: "warn-text small" }, t("build.memoryLow")) : null);
}

function stageItem(row) {
  const mark = row.status === "done" ? "✓" : row.status === "running" ? "▸" : "○";
  let right;
  if (row.status === "done") right = row.reused ? t("build.stageReused") : t("build.stageDone", { time: duration(row.seconds) });
  else if (row.status === "running") right = [countText(row) || percent(row.fraction), t("build.stageRunning", { time: duration(row.seconds) })].join(" · ");
  else right = t("build.stageWaiting");
  return h("li", { class: "stage " + row.status + (row.current ? " current" : "") },
    h("span", { class: "mark", "aria-hidden": "true" }, mark),
    h("span", { class: "name" }, stageLabel(row)),
    h("span", { class: "muted small right" }, right,
      row.status !== "done" && row.estimate_s ? h("span", { class: "adv" }, " · " + t("build.stageEstimate", { time: duration(row.estimate_s) })) : null),
    row.status === "running" && row.fraction > 0 ? h("div", { class: "bar thin stage-bar" },
      h("div", { class: "fill", style: { width: (row.fraction * 100).toFixed(1) + "%" } })) : null);
}

export function progressCard(job, prefix, extra) {
  const p = jobProgress(job);
  const f = p.fraction;
  const stages = p.detailed ? stageRows(job.backend) : null;
  const cur = stages && stages.current;
  let title, step;
  if (cur) {
    title = stageLabel(cur);
    step = t("build.stepOf", { n: stages.index + 1, count: stages.count });
  } else {
    const key = prefix + ".phase_" + job.phase;
    title = has(key) ? t(key) : job.phase;
    step = (job.phase_index + 1) + "/" + job.phase_count;
  }
  const running = cur && cur.status === "running" ? cur : null;
  const count = running ? countText(running) : "";
  return h("div", { class: "card progress-card" },
    h("div", { class: "phase-row" },
      h("strong", {}, title),
      h("span", { class: "muted" }, " (" + step + ")"),
      h("span", { class: "pct" }, p.detailed ? pct1(f) : percent(f))),
    h("div", { class: "bar", role: "progressbar", "aria-valuemin": "0", "aria-valuemax": "100",
               "aria-valuenow": String(Math.round(f * 100)) },
      h("div", { class: "fill", style: { width: (f * 100).toFixed(1) + "%" } })),
    timesLine(p),
    running && (count || running.fraction > 0)
      ? h("p", { class: "muted small" }, t("build.stageOf", { what: stageLabel(running), pct: count || percent(running.fraction) })) : null,
    p.stale ? h("p", { class: "warn-text small", role: "status" }, t("build.stale", { time: duration(p.age_s) })) : null,
    p.detailed ? memoryBlock(memoryInfo(job.backend)) : null,
    stages && stages.count ? keep("stages", h("details", { class: "stages" },
      h("summary", {}, t("build.stagesHeading")),
      h("ol", { class: "stage-list" }, stages.rows.map(stageItem)))) : null,
    p.detailed ? h("p", { class: "adv muted small" }, t("build.heartbeat", { time: duration(p.age_s) })) : null,
    h("p", { class: "adv muted small mono" }, job.message || ""),
    extra || null);
}

export function logBox(lines) {
  return keep("log", h("details", { class: "adv log" }, h("summary", {}, t("build.log")),
    h("pre", {}, (lines || []).join("\n"))));
}
