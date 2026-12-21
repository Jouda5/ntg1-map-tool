// Step 2: choose the disc image, open and verify it, analyse it.
import { h, replace } from "../dom.js";
import { t } from "../i18n.js";
import { bytes, number } from "../format.js";
import { createFileBrowser } from "../components/filebrowser.js";
import { progressCard, logBox } from "../components/progress.js";

export function mount(root, ctx) {
  let browsing = false, browser = null, startError = null;
  const body = h("div", { class: "view-body" });
  root.appendChild(h("section", { class: "view disc" }, h("h1", {}, t("disc.heading")), body));

  async function open(path, useCache = true) {
    startError = null;
    try {
      const r = await ctx.api.post("/api/disc/open", { path, use_cache: useCache });
      browsing = false;
      ctx.store.set({ job: r.job });
      ctx.watchJob();
    } catch (e) {
      startError = e;
      render(ctx.store.get());
    }
  }

  async function another() {
    try { await ctx.api.post("/api/disc/close"); } catch (e) { /* ignore */ }
    browsing = true;
    await ctx.refresh();
  }

  function fileBrowser() {
    if (!browser) {
      const s = ctx.store.get().server;
      browser = createFileBrowser(ctx, { mode: "iso", path: (s && s.settings.last_source_dir) || "", onChoose: (p) => open(p) });
    }
    return browser.el;
  }

  function discCard(d, ok) {
    const checked = d.verified ? d.manifest_files : 0;
    return h("div", { class: "card " + (ok ? "ok" : "warn") },
      h("p", { class: "status-line" }, h("span", { class: "badge " + (ok ? "ok" : "warn") }, ok ? "✓" : "!"),
        h("strong", {}, t("disc.summary", { label: d.label, software: d.software || "?" }))),
      h("p", {}, d.verified
        ? t("disc.sizeLine", { size: bytes(d.size), checked, files: d.manifest_files })
        : bytes(d.size) + " · " + t("disc.notVerified")),
      h("p", { class: "muted small mono" }, d.path),
      ok ? h("p", {}, t("disc.supported")) : null,
      h("p", { class: "adv muted small" }, t("disc.advMembers", { members: number(d.members), tiles: number(d.tiles), manifest: d.manifest })));
  }

  function render(state) {
    const s = state.server || {};
    const job = state.job && state.job.kind === "open" ? state.job : null;
    const d = s.disc;
    const parts = [];
    if (job && job.state === "running") {
      parts.push(h("p", {}, t("disc.opening")), progressCard(job, "disc", null), logBox(job.log));
    } else if (d && d.verified && s.analysis && !browsing) {
      parts.push(discCard(d, true),
        h("div", { class: "adv" },
          h("button", { type: "button", class: "secondary", onclick: () => open(d.path, false) }, t("disc.verifyAgain"))),
        h("div", { class: "nav-row" },
          h("div", {},
            h("button", { type: "button", class: "secondary", onclick: () => ctx.go("start") }, "‹ " + t("app.back")),
            " ",
            h("button", { type: "button", class: "secondary", onclick: another }, t("disc.other"))),
          h("button", { type: "button", class: "primary", onclick: () => ctx.go("regions") }, t("app.continue") + " ›")));
    } else {
      const err = startError || (job && job.state === "error" ? job.error : null);
      if (err && !browsing) {
        parts.push(h("div", { class: "card error-card", role: "alert" },
          h("p", {}, h("span", { class: "badge err" }, "!"), " ", ctx.errorText(err)),
          err.detail ? h("details", { class: "adv" }, h("summary", {}, t("app.details")), h("pre", {}, err.detail)) : null));
        if (d && !d.supported) parts.push(discCard(d, false));
      }
      if (job && job.state === "cancelled" && !browsing) parts.push(h("p", { class: "muted" }, t("errors.cancelled")));
      parts.push(h("p", {}, t("disc.chooseHint")), fileBrowser(),
        h("div", { class: "nav-row" },
          h("button", { type: "button", class: "secondary", onclick: () => ctx.go("start") }, "‹ " + t("app.back")), h("span")));
    }
    replace(body, parts);
  }

  return {
    update(state, prev) {
      if (!prev || state.server !== prev.server || state.job !== prev.job) render(state);
    },
  };
}
