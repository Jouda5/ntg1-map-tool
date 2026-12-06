// Modal dialogs on <dialog>: confirm, the DVD-image help, About. Esc closes them.
import { h } from "../dom.js";
import { t } from "../i18n.js";

function open(content, onClose) {
  const dlg = h("dialog", { class: "dialog" }, content);
  document.body.appendChild(dlg);
  dlg.addEventListener("close", () => { dlg.remove(); if (onClose) onClose(dlg.returnValue); });
  dlg.showModal();
  return dlg;
}

export function confirm(text) {
  return new Promise((resolve) => {
    const dlg = open(h("form", { method: "dialog" },
      h("p", {}, text),
      h("div", { class: "actions" },
        h("button", { value: "no", class: "secondary" }, t("app.no")),
        h("button", { value: "yes", class: "primary", autofocus: true }, t("app.yes")))),
      (v) => resolve(v === "yes"));
    dlg.querySelector("button.primary").focus();
  });
}

export function help() {
  open(h("form", { method: "dialog" },
    h("h2", {}, t("help.heading")),
    h("p", {}, t("help.intro")),
    h("h3", {}, t("help.macTitle")), h("p", {}, t("help.mac")),
    h("h3", {}, t("help.winTitle")), h("p", {}, t("help.win")),
    h("h3", {}, t("help.linuxTitle")), h("p", {}, h("code", {}, t("help.linux"))),
    h("p", { class: "muted" }, t("help.check")),
    h("div", { class: "actions" }, h("button", { class: "primary", value: "close" }, t("app.close")))));
}

export function about(ctx) {
  const s = ctx.store.get().server || { app: {} };
  const a = s.app || {};
  const status = h("p", { class: "muted", "aria-live": "polite" });
  open(h("form", { method: "dialog" },
    h("h2", {}, t("about.heading")),
    h("p", {}, t("app.title") + " — " + t("about.version", { version: a.version || "" })),
    h("p", { class: "muted" }, t("about.platform", { platform: a.platform || "", machine: a.machine || "", python: a.python || "" })),
    h("p", {}, t("about.licence")),
    h("h3", {}, t("about.cache")),
    h("p", {}, h("code", {}, a.cache_dir || "")),
    h("p", { class: "muted" }, t("about.cacheNote")),
    h("div", { class: "actions left" },
      h("button", { type: "button", class: "secondary", onclick: async () => {
        try { await ctx.api.post("/api/fs/reveal", { path: a.cache_dir }); } catch (e) { status.textContent = ctx.errorText(e); }
      } }, t("about.open")),
      h("button", { type: "button", class: "secondary", onclick: async () => {
        try { const r = await ctx.api.post("/api/cache/clear"); status.textContent = t("about.cleared", { n: r.removed }); }
        catch (e) { status.textContent = ctx.errorText(e); }
      } }, t("about.clear"))),
    status,
    h("div", { class: "actions" }, h("button", { class: "primary", value: "close" }, t("app.close")))));
}
