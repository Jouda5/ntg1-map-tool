import { h } from "../dom.js";
import { t } from "../i18n.js";
import * as dialogs from "../components/dialogs.js";

export function mount(root, ctx) {
  root.appendChild(h("section", { class: "view start" },
    h("h1", {}, t("start.heading")),
    h("p", { class: "lead" }, t("start.intro")),
    h("div", { class: "card" },
      h("h2", { class: "small-heading" }, t("start.needHeading")),
      h("ul", {}, h("li", {}, t("start.needIso")), h("li", {}, t("start.needCar")),
        h("li", {}, t("start.needSpace")))),
    h("div", { class: "card warn", role: "note" },
      h("strong", {}, t("start.warningHeading") + ". "), t("start.warning")),
    h("p", {}, h("button", { type: "button", class: "link", onclick: () => dialogs.help() }, t("start.help"))),
    h("div", { class: "nav-row" }, h("span"),
      h("button", { type: "button", class: "primary", onclick: () => ctx.go("disc") }, t("start.choose") + " ›"))));
  return {};
}
