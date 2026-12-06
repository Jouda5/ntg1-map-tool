// The in-app file browser (folders and .iso files, or folders only), served by
// /api/fs/list. createFileBrowser returns {el, load(path)}.
import { h, replace } from "../dom.js";
import { t } from "../i18n.js";
import { bytes } from "../format.js";

export function createFileBrowser(ctx, { mode, path, onChoose, onFolder }) {
  let listing = null, selected = null;
  const pathInput = h("input", { type: "text", class: "path", "aria-label": t("files.path"), spellcheck: "false",
                                 onkeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); load(pathInput.value); } } });
  const places = h("ul", { class: "places", "aria-label": t("files.places") });
  const list = h("ul", { class: "entries", role: "listbox", "aria-label": t("files.path") });
  const status = h("p", { class: "muted small", "aria-live": "polite" });
  const error = h("p", { class: "error", role: "alert" });
  const chooseBtn = h("button", { type: "button", class: "primary", disabled: true, onclick: () => choose() },
                      mode === "iso" ? t("files.choose") : t("files.chooseFolder"));

  const el = h("div", { class: "filebrowser" },
    h("div", { class: "fb-side" }, h("h3", { class: "small-heading" }, t("files.places")), places),
    h("div", { class: "fb-main" },
      h("div", { class: "fb-bar" },
        h("button", { type: "button", class: "secondary", onclick: () => listing && listing.parent && load(listing.parent),
                      title: t("files.up") }, "↑ " + t("files.up")),
        pathInput,
        h("button", { type: "button", class: "secondary", onclick: () => load(pathInput.value) }, t("files.go"))),
      error, list, status,
      h("div", { class: "actions" }, chooseBtn)));

  function choose() {
    if (mode === "iso" && selected) onChoose(join(listing.path, selected.name, listing.sep));
    else if (mode === "dir" && listing) onChoose(listing.path);
  }

  function join(dir, name, sep) { return dir.endsWith(sep) ? dir + name : dir + sep + name; }

  function renderListing() {
    pathInput.value = listing.path;
    replace(places, listing.roots.map((r) =>
      h("li", {}, h("button", { type: "button", class: "link", onclick: () => load(r.path) }, r.name))));
    const items = listing.entries.map((e) => {
      const isDir = e.type === "dir";
      const btn = h("button", {
        type: "button", class: "entry " + (isDir ? "dir" : "file") + (selected && selected.name === e.name ? " selected" : ""),
        role: "option", "aria-selected": selected && selected.name === e.name ? "true" : "false",
        onclick: () => {
          if (isDir) load(join(listing.path, e.name, listing.sep));
          else { selected = e; renderListing(); chooseBtn.disabled = false; }
        },
        ondblclick: () => { if (!isDir) { selected = e; choose(); } },
      }, h("span", { class: "icon", "aria-hidden": "true" }, isDir ? "📁" : "💿"),
         h("span", { class: "name" }, e.name),
         isDir ? null : h("span", { class: "size" }, bytes(e.size)));
      return h("li", {}, btn);
    });
    replace(list, items.length ? items : h("li", { class: "muted empty" }, mode === "iso" ? t("files.empty") : t("files.emptyDirs")));
    const bits = [];
    if (listing.free_bytes !== null && listing.free_bytes !== undefined) bits.push(t("files.free", { free: bytes(listing.free_bytes) }));
    if (!listing.writable) bits.push(t("files.readonly"));
    status.textContent = bits.join(" · ");
    chooseBtn.disabled = mode === "iso" ? !selected : false;
  }

  async function load(p) {
    error.textContent = "";
    status.textContent = t("files.loading");
    try {
      const data = await ctx.api.get("/api/fs/list?mode=" + mode + "&path=" + encodeURIComponent(p || ""));
      if (!listing || data.path !== listing.path) selected = null;
      listing = data;
      renderListing();
      if (onFolder) onFolder(listing);
    } catch (e) {
      status.textContent = "";
      error.textContent = ctx.errorText(e);
    }
  }

  load(path || "");
  return { el, load, get listing() { return listing; } };
}
