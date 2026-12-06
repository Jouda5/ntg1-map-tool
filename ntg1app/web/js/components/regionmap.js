// The preview map: the country raster from the disc (PNG, pixel value = country index),
// painted by selection; click toggles a region, hover highlights it.
import { h } from "../dom.js";
import { withToken } from "../api.js";
import { paint, regionOfCountry, regionOfPixel } from "../state.js";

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

export function createRegionMap({ analysis, names, titleOf, onToggle, onHover }) {
  const canvas = h("canvas", { class: "regionmap", role: "img", "aria-label": "Map of the regions" });
  const tip = h("div", { class: "maptip", hidden: true });
  const el = h("div", { class: "mapbox" }, canvas, tip);
  const countryRegion = regionOfCountry(analysis.countries);
  const byIndex = new Map(analysis.countries.map((c) => [c.index, c]));
  let raster = null, coverage = null, selection = [], hover = null, buffer = null, boxes = null;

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
    paint(values, width, height, countryRegion, selection, hover, coverage, img.data);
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

  function pixelAt(e) {
    const r = canvas.getBoundingClientRect();
    const x = Math.floor((e.clientX - r.left) / r.width * raster.width);
    const y = Math.floor((e.clientY - r.top) / r.height * raster.height);
    return [x, y];
  }

  canvas.addEventListener("mousemove", (e) => {
    if (!raster) return;
    const [x, y] = pixelAt(e);
    const r = regionOfPixel(raster.values, raster.width, x, y, countryRegion);
    const v = r === null ? 0 : raster.values[y * raster.width + x];
    if (r !== hover) { hover = r; draw(); if (onHover) onHover(r); }
    if (r === null) { tip.hidden = true; canvas.style.cursor = "default"; return; }
    canvas.style.cursor = "pointer";
    const c = byIndex.get(v);
    tip.textContent = (c ? (names[c.code] || c.code) + " — " : "") + titleOf(r);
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
    const [x, y] = pixelAt(e);
    const r = regionOfPixel(raster.values, raster.width, x, y, countryRegion);
    if (r !== null) onToggle(r);
  });
  const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(() => draw()) : null;
  if (ro) ro.observe(canvas);

  const ready = loadValues(analysis.preview.url).then((r) => {
    raster = r; boxes = boxesOf(r.values, r.width, r.height); draw();
  });

  return {
    el, ready,
    setSelection(s) { selection = s; draw(); },
    setHover(r) { if (r !== hover) { hover = r; draw(); } },
    async setCoverage(url) {
      if (!url) { coverage = null; draw(); return; }
      try { coverage = (await loadValues(url)).values; } catch (e) { coverage = null; }
      draw();
    },
    destroy() { if (ro) ro.disconnect(); },
  };
}
