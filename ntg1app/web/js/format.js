// Formatting helpers (pure, tested in Node).

// Decimal units, as disc capacities are given: 4.7 GB = 4,700,000,000 bytes.
export function bytes(n, digits) {
  if (n === null || n === undefined || isNaN(n)) return "–";
  const units = ["bytes", "kB", "MB", "GB", "TB"];
  let i = 0, v = Number(n);
  while (Math.abs(v) >= 1000 && i < units.length - 1) { v /= 1000; i++; }
  if (i === 0) return Math.round(v) + " " + units[0];
  const d = digits !== undefined ? digits : (Math.abs(v) >= 100 ? 0 : Math.abs(v) >= 10 ? 1 : 2);
  return v.toFixed(d) + " " + units[i];
}

export function number(n) {
  if (n === null || n === undefined) return "–";
  return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

export function duration(seconds) {
  if (seconds === null || seconds === undefined || isNaN(seconds)) return "–";
  let s = Math.max(0, Math.round(seconds));
  const h = Math.floor(s / 3600); s -= 3600 * h;
  const m = Math.floor(s / 60); s -= 60 * m;
  if (h) return h + " h " + m + " min";
  if (m) return m + " min" + (m < 10 && s ? " " + s + " s" : "");
  return s + " s";
}

// When something ends, ``seconds`` from ``now`` (a Date): {day: 0 today, 1 tomorrow, 2+
// later; time: "14:05"; weekday: the day's index 0-6}.
export function finishAt(seconds, now) {
  if (seconds === null || seconds === undefined || isNaN(seconds)) return null;
  const end = new Date(now.getTime() + Math.max(0, seconds) * 1000);
  const midnight = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  const day = Math.round((midnight(end) - midnight(now)) / 86400000);
  const p = (x) => String(x).padStart(2, "0");
  return { day, time: p(end.getHours()) + ":" + p(end.getMinutes()), weekday: end.getDay() };
}

export function percent(f) {
  return Math.round(Math.max(0, Math.min(1, f || 0)) * 100) + " %";
}

export function ymd(date) {
  const p = (x) => String(x).padStart(2, "0");
  return date.getFullYear() + p(date.getMonth() + 1) + p(date.getDate());
}

// NTG1-<codes>[-OSM]-<yyyymmdd>.iso: country codes of the selection, at most 8, then +N;
// -OSM when the map data comes from OpenStreetMap.
export function defaultFileName(codes, date, osm) {
  const list = codes.slice(0, 8);
  const more = codes.length > 8 ? "+" + (codes.length - 8) : "";
  return "NTG1-" + list.join("-") + (more ? "-" + more : "") + (osm ? "-OSM" : "") + "-" + ymd(date) + ".iso";
}

// A file name the backend accepts: no path separators, not empty.
export function validFileName(name) {
  const n = (name || "").trim();
  return n.length > 0 && n !== "." && n !== ".." && !/[\\/\0]/.test(n);
}

export function withIso(name) {
  const n = (name || "").trim();
  return /\.iso$/i.test(n) ? n : n + ".iso";
}

export function joinPath(dir, name, sep) {
  if (!dir) return name;
  return dir.endsWith(sep) ? dir + name : dir + sep + name;
}

export function shortHash(hex) {
  return hex ? hex.slice(0, 8) + "…" + hex.slice(-6) : "";
}
