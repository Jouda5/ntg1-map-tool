import { h, replace } from "../dom.js";
import { t } from "../i18n.js";

export function render(ol, current, steps) {
  const at = steps.indexOf(current);
  replace(ol, steps.map((s, i) =>
    h("li", { class: i < at ? "done" : i === at ? "current" : "", "aria-current": i === at ? "step" : null },
      h("span", { class: "num" }, String(i + 1)), h("span", { class: "label" }, t("steps." + s)))));
}
