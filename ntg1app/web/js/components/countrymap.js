// The preview map: the country raster from the disc (PNG, pixel value = country index),
// each country coloured by what happens to it; click toggles a country, hover highlights it.
import { h } from "../dom.js";
import { withToken } from "../api.js";
import { countryAt, darker, paintCountries } from "../state.js";

function loadValues(url) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas");
      c.width = img.naturalWidth; c.height = img.naturalHeight;
      const g = c.getContext("2d", { willReadFrequently: true });
      g.imageSmoothingEnabled = false;
      g.drawImage(img, 0, 0);
      const rgba = g.getImageData(0, 0, c.width, c.height).data;
      const values = new Uint8Array(c.width * c.height);
      for (let i = 0; i < values.length; i++) values[i] = rgba[i * 4];
      resolve({ values, width: c.width, height: c.height });
    };
    img.onerror = () => reject(new Error("image " + url));
    img.src = withToken(url);
  });
}

// colourOf(code) -> [r, g, b]; tipOf(code) -> text; onClick(code); onHover(code or null).
export function createCountryMap({ analysis, colourOf, tipOf, onClick, onHover }) {
  const canvas = h("canvas", { class: "regionmap", role: "img", "aria-label": "Map of the countries" });
  const tip = h("div", { class: "maptip", hidden: true });
  const el = h("div", { class: "mapbox" }, canvas, tip);
  const byIndex = new Map(analysis.countries.map((c) => [c.index, c]));
  let raster = null, hover = null, boxes = null;

  function boxesOf(values, width, height) {
    const out = new Map();
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const v = values[y * width + x];
        if (!v) continue;
        let b = out.get(v);
        if (!b) { b = [x, y, x, y]; out.set(v, b); }
        if (x < b[0]) b[0] = x; if (x > b[2]) b[2] = x;
        if (y < b[1]) b[1] = y; if (y > b[3]) b[3] = y;
      }
    }
    return out;
  }

  function draw() {
    if (!raster) return;
    const { values, width, height } = raster;
    if (canvas.width !== width) { canvas.width = width; canvas.height = height; }
    const g = canvas.getContext("2d");
    const img = g.createImageData(width, height);
    paintCountries(values, width, height, (v) => {
      const c = byIndex.get(v);
      const col = colourOf(c ? c.code : null);
      return c && c.code === hover ? darker(col) : col;
    }, img.data);
    g.putImageData(img, 0, 0);
    // labels: country codes where the country is wider than its label
    const scale = canvas.clientWidth ? canvas.clientWidth / width : 1;
    const px = 11 / scale;
    g.font = "600 " + px.toFixed(1) + "px system-ui, sans-serif";
    g.textAlign = "center"; g.textBaseline = "middle";
    for (const c of analysis.countries) {
      if (!c.label_px) continue;
      const b = boxes.get(c.index);
      const w = g.measureText(c.code).width;
      if (!b || (b[2] - b[0]) < w * 1.2) continue;
      g.lineWidth = px / 4; g.strokeStyle = "rgba(255,255,255,0.85)";
      g.strokeText(c.code, c.label_px[0], c.label_px[1]);
      g.fillStyle = "#222";
      g.fillText(c.code, c.label_px[0], c.label_px[1]);
    }
  }

  function codeAt(e) {
    const r = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - r.left) / r.width * raster.width);
    const y = Math.floor((e.clientY - r.top) / r.height * raster.height);
    const c = byIndex.get(countryAt(raster.values, raster.width, x, y));
    return c && c.region !== null && c.region !== undefined ? c.code : null;
  }

  canvas.addEventListener("mousemove", (e) => {
    if (!raster) return;
    const code = codeAt(e);
    if (code !== hover) { hover = code; draw(); if (onHover) onHover(code); }
    if (code === null) { tip.hidden = true; canvas.style.cursor = "default"; return; }
    canvas.style.cursor = "pointer";
    tip.textContent = tipOf(code);
    const box = el.getBoundingClientRect();
    tip.style.left = (e.clientX - box.left + 12) + "px";
    tip.style.top = (e.clientY - box.top + 12) + "px";
    tip.hidden = false;
  });
  canvas.addEventListener("mouseleave", () => {
    tip.hidden = true;
    if (hover !== null) { hover = null; draw(); if (onHover) onHover(null); }
  });
  canvas.addEventListener("click", (e) => {
    if (!raster) return;
    const code = codeAt(e);
    if (code !== null) onClick(code);
  });
  // The map keeps its shape and is as large as its box allows, so the step fits the window.
  let fitted = "";
  function fit() {
    if (!raster) return;
    const cs = getComputedStyle(el);
    const aw = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    const ah = el.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
    if (aw <= 0 || ah <= 0) return;
    const scale = Math.min(aw / raster.width, ah / raster.height);
    const size = Math.floor(raster.width * scale) + "x" + Math.floor(raster.height * scale);
    if (size === fitted) return;
    fitted = size;
    canvas.style.width = Math.floor(raster.width * scale) + "px";
    canvas.style.height = Math.floor(raster.height * scale) + "px";
    draw();                          // the labels' size depends on the scale
  }
  const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => fit()) : null;
  if (ro) ro.observe(el);

  const ready = loadValues(analysis.preview.url).then((r) => {
    raster = r; boxes = boxesOf(r.values, r.width, r.height); fitted = ""; fit(); draw();
  });

  return {
    el, ready,
    redraw() { draw(); },
    setHover(code) { if (code !== hover) { hover = code; draw(); } },
    destroy() { if (ro) ro.disconnect(); },
  };
}
