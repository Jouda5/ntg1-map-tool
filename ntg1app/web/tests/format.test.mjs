import { test } from "node:test";
import assert from "node:assert/strict";
import { bytes, number, duration, defaultFileName, validFileName, withIso, joinPath } from "../js/format.js";

test("bytes in decimal units", () => {
  assert.equal(bytes(2400593920), "2.40 GB");
  assert.equal(bytes(437800000), "438 MB");
  assert.equal(bytes(38000000), "38.0 MB");
  assert.equal(bytes(512), "512 bytes");
  assert.equal(bytes(4700372992), "4.70 GB");
  assert.equal(bytes(null), "–");
});

test("numbers and durations", () => {
  assert.equal(number(64729), "64,729");
  assert.equal(duration(42), "42 s");
  assert.equal(duration(452), "7 min 32 s");
  assert.equal(duration(1500), "25 min");
  assert.equal(duration(3 * 3600 + 120), "3 h 2 min");
});

test("default file name", () => {
  const d = new Date(2026, 11, 2);
  assert.equal(defaultFileName(["FR", "MO", "AN", "BE", "NL", "LU", "CH", "LI", "DE"], d),
    "NTG1-FR-MO-AN-BE-NL-LU-CH-LI-+1-20261202.iso");
  assert.equal(defaultFileName(["LU"], d), "NTG1-LU-20261202.iso");
  assert.equal(defaultFileName(["LU"], d, true), "NTG1-LU-OSM-20261202.iso");
});

test("file names", () => {
  assert.ok(validFileName("disc.iso"));
  assert.ok(!validFileName(""));
  assert.ok(!validFileName("../x.iso"));
  assert.ok(!validFileName("a\\b.iso"));
  assert.equal(withIso("disc"), "disc.iso");
  assert.equal(withIso("disc.ISO"), "disc.ISO");
  assert.equal(joinPath("/a/b", "c.iso", "/"), "/a/b/c.iso");
  assert.equal(joinPath("C:\\", "c.iso", "\\"), "C:\\c.iso");
});

test("finish time", async () => {
  const { finishAt } = await import("../js/format.js");
  const now = new Date(2026, 11, 7, 22, 30);
  assert.deepEqual(finishAt(600, now), { day: 0, time: "22:40", weekday: 1 });
  assert.deepEqual(finishAt(3 * 3600, now), { day: 1, time: "01:30", weekday: 2 });
  assert.equal(finishAt(50 * 3600, now).day, 3);
  assert.equal(finishAt(null, now), null);
});
