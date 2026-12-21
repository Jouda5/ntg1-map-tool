// Boot, store, header and stepper, polling, and switching between views.
import { api, initToken } from "./api.js";
import { h, replace } from "./dom.js";
import { t, has } from "./i18n.js";
import { STEPS } from "./steps.js";
import { DEFAULT_OPTIONS, initialState, stepFor } from "./state.js";
import * as stepper from "./components/stepper.js";
import * as dialogs from "./components/dialogs.js";
import * as start from "./views/start.js";
import * as source from "./views/source.js";
import * as regions from "./views/regions.js";
import * as output from "./views/output.js";
import * as build from "./views/build.js";
import * as done from "./views/done.js";

const VIEWS = { start, disc: source, regions, save: output, building: build, done };
const KEEP = ["step", "selection", "options", "output"];

function createStore(initial) {
  let state = initial;
  const listeners = new Set();
  return {
    get: () => state,
    set(patch) {
      const prev = state;
      state = { ...state, ...(typeof patch === "function" ? patch(state) : patch) };
      for (const fn of [...listeners]) fn(state, prev);
    },
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  };
}

function restore() {
  try {
    const saved = JSON.parse(sessionStorage.getItem("ntg1.ui") || "{}");
    const out = {};
    for (const k of KEEP) if (k in saved) out[k] = saved[k];
    return out;
  } catch (e) { return {}; }
}

function persist(state) {
  try {
    const out = {};
    for (const k of KEEP) out[k] = state[k];
    sessionStorage.setItem("ntg1.ui", JSON.stringify(out));
  } catch (e) { /* ignore */ }
}

export function errorText(err) {
  if (!err) return "";
  const code = err.code || "internal";
  const key = has("errors." + code) ? "errors." + code : "errors.internal";
  const vars = { ...(err.vars || {}) };
  for (const k of ["need", "free"]) {
    if (typeof vars[k] === "number") vars[k] = (vars[k] / 1e9).toFixed(1) + " GB";
  }
  return t(key, vars);
}

const store = createStore(initialState());
let view = null, viewStep = null, pollTimer = null, pingTimer = null;

const ctx = {
  store, api, t, errorText,
  go(step) {
    store.set({ step });
  },
  async refresh() {
    const server = await api.get("/api/state");
    store.set({ server, job: server.job, offline: false });
    return server;
  },
  watchJob() { startPolling(); },
};

function startPolling() {
  if (pollTimer) return;
  pollTimer = setInterval(async () => {
    try {
      const { job } = await api.get("/api/job");
      store.set({ job, offline: false });
      if (!job || job.state !== "running") {
        clearInterval(pollTimer); pollTimer = null;
        await ctx.refresh();
      }
    } catch (e) {
      store.set({ offline: e.code === "offline" });
    }
  }, 500);
}

function mountView(state) {
  const main = document.getElementById("main");
  if (view && view.unmount) view.unmount();
  replace(main);
  viewStep = state.step;
  view = VIEWS[state.step].mount(main, ctx);
  if (view && view.update) view.update(state, null);
  const heading = main.querySelector("h1");
  if (heading) { heading.setAttribute("tabindex", "-1"); heading.focus({ preventScroll: true }); }
}

function renderHeader(state) {
  document.body.classList.toggle("adv-on", !!state.advanced);
  const adv = document.getElementById("adv-toggle");
  adv.checked = !!state.advanced;
  stepper.render(document.getElementById("stepper"), state.step, STEPS);
  const banner = document.getElementById("banner");
  if (state.stopped) replace(banner, h("div", { class: "banner" }, t("app.stopped")));
  else if (state.offline) replace(banner, h("div", { class: "banner warn" }, t("app.offline")));
  else replace(banner);
}

async function setAdvanced(on) {
  store.set({ advanced: on });
  try { await api.put("/api/settings", { advanced: on }); } catch (e) { /* not important */ }
}

async function quit() {
  const running = store.get().job && store.get().job.state === "running";
  const ok = await dialogs.confirm(t(running ? "app.quitBusy" : "app.quitConfirm"));
  if (!ok) return;
  try { await api.post("/api/quit", { force: running }); } catch (e) { /* stopping anyway */ }
  clearInterval(pingTimer);
  store.set({ stopped: true });
}

function buildShell() {
  const app = document.getElementById("app");
  replace(app,
    h("header", { class: "top" },
      h("div", { class: "title-row" },
        h("span", { class: "app-title" }, t("app.title")),
        h("div", { class: "header-actions" },
          h("label", { class: "switch" },
            h("input", { type: "checkbox", id: "adv-toggle", role: "switch",
                         onchange: (e) => setAdvanced(e.target.checked) }),
            h("span", {}, t("app.advanced"))),
          h("button", { class: "link", type: "button", onclick: () => dialogs.about(ctx) }, t("app.about")),
          h("button", { class: "link", type: "button", onclick: quit }, t("app.quit")))),
      h("nav", { "aria-label": "Steps" }, h("ol", { id: "stepper", class: "stepper" }))),
    h("div", { id: "banner", "aria-live": "polite" }),
    h("main", { id: "main" }));
}

async function boot() {
  document.title = t("app.title");
  initToken();
  buildShell();
  let server;
  try {
    server = await api.get("/api/state");
  } catch (e) {
    replace(document.getElementById("main"), h("p", { class: "error" }, errorText(e)));
    return;
  }
  const saved = restore();
  const state = { ...store.get(), ...saved, server, job: server.job, advanced: !!server.settings.advanced };
  // options saved by an older version (map source, keep_original) fall back to the defaults
  state.options = { ...DEFAULT_OPTIONS, ...(saved.options || {}) };
  if (!Array.isArray(state.options.osm)) state.options.osm = [];
  state.step = stepFor(server, saved.step || "start");
  store.set(state);
  store.subscribe((s, prev) => {
    persist(s);
    renderHeader(s);
    if (s.step !== viewStep) mountView(s);
    else if (view && view.update) view.update(s, prev);
  });
  renderHeader(store.get());
  mountView(store.get());
  if (server.job && server.job.state === "running") startPolling();
  pingTimer = setInterval(async () => {
    try {
      const r = await api.post("/api/ping");
      if (store.get().offline) store.set({ offline: false });
      if (r.job_running && !pollTimer) {          // a job started elsewhere (another tab)
        const server = await ctx.refresh();
        store.set({ step: stepFor(server, store.get().step) });
        startPolling();
      }
    }
    catch (e) { if (e.code === "offline") store.set({ offline: true }); }
  }, 10000);
  window.addEventListener("pagehide", () => api.beacon("/api/bye"));
}

boot();
