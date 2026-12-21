// Renders icon.svg to a PNG with the browser that Playwright drives (a tool for
// make_icons.py, not part of the app):  node render.js icon.svg out.png SIZE [SCALE]
// SCALE > 1 zooms in on the centre, for the Windows and Linux icons without the
// macOS margin.
const { chromium } = require("playwright");
const fs = require("fs");
const [svgPath, out, size, scale] = process.argv.slice(2);
(async () => {
  const svg = fs.readFileSync(svgPath, "utf8");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +size, height: +size } });
  const s = +(scale || 1);
  await p.setContent(`<html><body style="margin:0;background:transparent">
    <div style="width:${size}px;height:${size}px;overflow:hidden">
    <img src="data:image/svg+xml;base64,${Buffer.from(svg).toString("base64")}" style="width:${size*s}px;height:${size*s}px;margin:${-(s-1)*size/2}px"></div></body></html>`);
  await p.waitForTimeout(200);
  await p.screenshot({ path: out, omitBackground: true });
  await b.close();
})();
