// Step 5: the running build, with cancel; errors and stops end here too.
import { h, replace } from "../dom.js";
import { t } from "../i18n.js";
import { progressCard, logBox } from "../components/progress.js";
import * as dialogs from "../components/dialogs.js";

export function mount(root, ctx) {
  const body = h("div", { class: "view-body" });
  root.appendChild(h("section", { class: "view building" }, h("h1", {}, t("build.heading")), body));

  async function cancel() {
    if (!(await dialogs.confirm(t("build.cancelConfirm")))) return;
    try { const r = await ctx.api.post("/api/job/cancel"); ctx.store.set({ job: r.job }); } catch (e) { /* polling shows it */ }
  }

  function render(state) {
    const job = state.job && state.job.kind === "build" ? state.job : null;
    if (!job) {
      replace(body, h("p", { class: "muted" }, t("app.loading")));
      return;
    }
    if (job.state === "done") { ctx.go("done"); return; }
    if (job.state === "running") {
      replace(body,
        progressCard(job, "build", null),
        h("p", { class: "muted small" }, t("build.keepOpen")),
        logBox(job.log),
        h("div", { class: "nav-row" }, h("span"),
          h("button", { type: "button", class: "danger", disabled: job.cancel_requested, onclick: cancel },
            job.cancel_requested ? t("build.cancelling") : t("build.cancel"))));
      return;
    }
    const err = job.error;
    const stopped = job.state === "cancelled";
    replace(body,
      h("div", { class: "card " + (stopped ? "warn" : "error-card"), role: "alert" },
        h("h2", { class: "small-heading" }, stopped ? t("build.stoppedHeading") : t("build.failedHeading")),
        h("p", {}, stopped ? ctx.errorText(err && err.code === "cancelled_unchecked" ? err : { code: "cancelled" }) : ctx.errorText(err)),
        err && err.detail ? h("details", { class: "adv" }, h("summary", {}, t("app.details")), h("pre", {}, err.detail)) : null),
      logBox(job.log),
      h("div", { class: "nav-row" },
        h("button", { type: "button", class: "secondary", onclick: () => ctx.go("regions") }, "‹ " + t("steps.regions")),
        h("button", { type: "button", class: "primary", onclick: () => ctx.go("save") }, t("steps.save"))));
  }

  return { update(state, prev) { if (!prev || state.job !== prev.job) render(state); } };
}
