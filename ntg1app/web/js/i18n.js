// t("screen.key", {vars}): the user-visible text for a key, with {name} placeholders filled.
// A missing key shows as [key], so it is easy to spot.
import strings from "./strings.en.js";

let table = strings;

export function setStrings(s) { table = s; }

export function lookup(key, from = table) {
  let v = from;
  for (const part of key.split(".")) {
    if (v === null || typeof v !== "object" || !(part in v)) return undefined;
    v = v[part];
  }
  return v;
}

export function fill(text, vars) {
  return text.replace(/\{(\w+)\}/g, (m, name) => (vars && name in vars ? String(vars[name]) : m));
}

export function t(key, vars) {
  const v = lookup(key);
  if (typeof v !== "string") return "[" + key + "]";
  return fill(v, vars);
}

export function has(key) { return typeof lookup(key) === "string"; }
