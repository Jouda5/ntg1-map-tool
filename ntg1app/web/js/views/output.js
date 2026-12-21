// Step 4: folder and file name, checks, options, then Build.
import { h, replace } from "../dom.js";
import { t, lookup } from "../i18n.js";
import { bytes, defaultFileName, joinPath, validFileName, withIso } from "../format.js";
import { createFileBrowser } from "../components/filebrowser.js";
import { buildRequest, keptOriginal, keptRegions, nameCodes, osmCountries, wholeDisc } from "../state.js";

export function mount(root, ctx) {
  const state0 = ctx.store.get();
  const server = state0.server;
  const regions = server.analysis.regions;
  const names = lookup("countries") || {};
  let output = { ...state0.output };
  if (!output.dir) output.dir = server.disc.output_dir || server.settings.last_output_dir || "";
  if (!output.nameTouched || !output.name) {
    const kept = keptRegions(state0.selection, regions);
    output.name = defaultFileName(nameCodes(kept, regions, osmCountries(kept, state0.options, regions)), new Date(), true);
    output.nameTouched = false;
  }
  ctx.store.set({ output });

  let check = null, checking = false, browser = null, browsing = false, timer = null, startError = null, seq = 0;
  const folderLine = h("p", { class: "mono path-line" });
  const browserBox = h("div", { class: "browser-box" });
  const nameInput = h("input", { type: "text", class: "name", id: "out-name", spellcheck: "false", value: output.name,
    oninput: (e) => { setOutput({ name: e.target.value, nameTouched: true }); } });
  const problems = h("div", { "aria-live": "polite" });
  const summary = h("div", { class: "card" });
  const opts = h("div", { class: "adv options" });
  const buildBtn = h("button", { type: "button", class: "primary", onclick: () => startBuild() }, t("save.build"));

  root.appendChild(h("section", { class: "view save" },
    h("h1", {}, t("save.heading")),
    h("div", { class: "field" }, h("span", { class: "label" }, t("save.folder")), folderLine,
      h("button", { type: "button", class: "secondary small", onclick: () => { browsing = !browsing; renderBrowser(); } }, t("save.change"))),
    browserBox,
    h("div", { class: "field" }, h("label", { class: "label", for: "out-name" }, t("save.name")), nameInput),
    problems, opts, summary,
    h("div", { class: "nav-row" },
      h("button", { type: "button", class: "secondary", onclick: () => ctx.go("regions") }, "‹ " + t("app.back")), buildBtn)));

  function setOutput(patch) {
    output = { ...output, ...patch };
    ctx.store.set({ output });
    scheduleCheck();
  }

  function renderBrowser() {
    if (!browsing) { replace(browserBox); return; }
    if (!browser) {
      browser = createFileBrowser(ctx, { mode: "dir", path: output.dir,
        onChoose: (p) => { browsing = false; renderBrowser(); setOutput({ dir: p }); render(); } });
    }
    replace(browserBox, browser.el);
  }

  function scheduleCheck() {
    clearTimeout(timer);
    checking = true;
    render();
    timer = setTimeout(runCheck, 300);
  }

  async function runCheck() {
    const my = ++seq;
    const s = ctx.store.get();
    if (!validFileName(output.name)) {
      check = { problems: [{ code: "bad_name", vars: {} }] };
      checking = false; render(); return;
    }
    try {
      const r = await ctx.api.post("/api/output/check", {
        output_dir: output.dir, output_name: withIso(output.name), regions: keptRegions(s.selection, regions),
        keep_trailing: s.options.keep_trailing, source: "osm",
        keep_original: keptOriginal(s.selection, s.options, regions) });
      if (my !== seq) return;
      check = r;
    } catch (e) {
      if (my !== seq) return;
      check = { problems: [{ code: e.code, vars: e.vars }] };
    }
    checking = false;
    render();
  }

  async function startBuild() {
    startError = null;
    const s = ctx.store.get();
    buildBtn.disabled = true;
    try {
      const r = await ctx.api.post("/api/build", buildRequest(s.selection, s.options, { dir: output.dir, name: withIso(output.name) }, regions));
      ctx.store.set({ job: r.job });
      ctx.watchJob();
      ctx.go("building");
    } catch (e) {
      startError = e;
      render();
    }
  }

  function render() {
    const s = ctx.store.get();
    const a = s.server.app;
    folderLine.textContent = output.dir;
    const items = [];
    if (startError) items.push(h("p", { class: "error", role: "alert" }, ctx.errorText(startError)));
    for (const p of (check && check.problems) || []) items.push(h("p", { class: "error" }, ctx.errorText(p)));
    const wanted = a.osm_memory_wanted_bytes;
    if (a.memory_bytes && a.memory_bytes < wanted) {
      items.push(h("p", { class: "warn-text" }, t("save.memoryLow", { memory: bytes(a.memory_bytes, 0), wanted: bytes(wanted, 0) })));
    }
    replace(problems, items);
    const o = s.options;
    const box = (label, checked, set, disabled) => h("label", { class: "check" + (disabled ? " disabled" : "") },
      h("input", { type: "checkbox", checked, disabled, onchange: (e) => set(e.target.checked) }), " ", label);
    replace(opts,
      box(t("save.optVerify"), !!o.verify, (v) => ctx.store.set((st) => ({ options: { ...st.options, verify: v } }))));
    const path = check && check.path ? check.path : joinPath(output.dir, withIso(output.name), a.sep || "/");
    const kept = keptRegions(s.selection, regions);
    const rebuilt = osmCountries(kept, o, regions).map((c) => names[c] || c).join(", ");
    replace(summary,
      h("h2", { class: "small-heading" }, t("save.summaryHeading")),
      h("p", {}, wholeDisc(kept, regions) ? t("save.summaryWhole", { list: rebuilt })
        : t("save.summaryRegions", { regions: kept.length, all: regions.length, list: rebuilt })),
      h("p", { class: "mono" }, path),
      check && check.need_bytes ? h("p", { class: "muted" }, t("save.sizeLine", {
        size: bytes(check.need_bytes / 1.05), free: check.free_bytes === null ? "?" : bytes(check.free_bytes) })) : null,
      h("p", { class: "muted" }, t("save.timeOsm")),
      h("p", { class: "muted" }, t("save.summary2")));
    const blocked = checking || !check || (check.problems && check.problems.length) || !osmCountries(kept, o, regions).length;
    buildBtn.disabled = !!blocked;
    buildBtn.textContent = checking ? t("save.checking") : t("save.build");
  }

  scheduleCheck();
  return {
    update(state, prev) { if (prev && state.options !== prev.options) render(); },
    unmount() { clearTimeout(timer); },
  };
}
