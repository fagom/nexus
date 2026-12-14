// Open every built animation in Chrome, seek through it and report layout problems.
//   node scripts/check-anim.mjs [filter] [--sheets <dir>]
import { createServer } from "node:http";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const pub = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../public");
const args = process.argv.slice(2);
const sheetAt = args.indexOf("--sheets");
const sheets = sheetAt >= 0 ? args.splice(sheetAt, 2)[1] : null;
const ids = JSON.parse(readFileSync(path.join(pub, "anim/index.json"), "utf8")).filter((id) => !args.length || args.some((a) => id.includes(a)));

const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".woff2": "font/woff2" };
const server = createServer((req, res) => {
  const file = path.join(pub, decodeURIComponent(new URL(req.url, "http://x").pathname));
  if (!file.startsWith(pub) || !existsSync(file)) return void res.writeHead(404).end();
  res.writeHead(200, { "content-type": types[path.extname(file)] ?? "application/octet-stream" }).end(readFileSync(file));
});
await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
let errors = [];
page.on("pageerror", (e) => errors.push(e.message));
let failed = 0;

for (const id of ids) {
  errors = [];
  await page.goto(`http://127.0.0.1:${server.address().port}/anim/${id}.html?theme=${args.includes("light") ? "light" : "dark"}`);
  const duration = Number(await page.getAttribute("#root", "data-duration"));
  const problems = new Map();
  const seek = (t) => page.evaluate((ms) => document.getAnimations().forEach((a) => { a.pause(); a.currentTime = ms; }), t * 1000);
  for (let t = 0.2; duration && t < duration; t += 0.7) {
    await seek(t);
    const found = await page.evaluate(() => {
      const opacity = (n) => { let o = 1; for (; n && n.id !== "root"; n = n.parentElement) o *= Number(getComputedStyle(n).opacity); return o; };
      const texts = [...document.querySelectorAll("svg text")].filter((n) => n.textContent.trim() && opacity(n) > 0.6)
        .map((n) => ({ s: n.textContent, r: n.getBoundingClientRect() }));
      const out = texts.filter(({ r }) => r.left < 0 || r.right > 1280 || r.top < 0 || r.bottom > 578).map(({ s }) => `outside: ${s}`);
      for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
        const p = texts[i].r, q = texts[j].r;
        const w = Math.min(p.right, q.right) - Math.max(p.left, q.left), h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
        if (w > 4 && h > 5) out.push(`overlap: "${texts[i].s}" / "${texts[j].s}"`);
      }
      for (const c of document.querySelectorAll(".caption")) if (opacity(c) > 0.6 && c.firstChild.getBoundingClientRect().height > 92) out.push(`caption too long: ${c.textContent.slice(0, 40)}`);
      return out;
    });
    // A clash that lasts is a layout bug; one seen in a single sample is something passing by.
    for (const f of found) problems.set(f, (problems.get(f) ?? 0) + 1);
  }
  const bad = [...errors, ...[...problems].filter(([, n]) => n > 2).map(([f]) => f)];
  if (!duration) bad.push("did not build");
  if (duration > 90 || duration < 15) bad.push(`duration ${duration}s`);
  if (bad.length) failed++;
  console.log(`${bad.length ? "✗" : "✓"} ${id} ${duration}s${bad.length ? "\n    " + bad.slice(0, 8).join("\n    ") : ""}`);

  if (sheets && duration) {
    const shots = [];
    for (const f of [0.14, 0.3, 0.46, 0.62, 0.78, 0.97]) { await seek(duration * f); shots.push((await page.screenshot({ type: "jpeg", quality: 70 })).toString("base64")); }
    const sheet = await browser.newPage({ viewport: { width: 1280, height: 1080 } });
    await sheet.setContent(`<body style="margin:0;background:#888;display:grid;grid-template-columns:1fr 1fr;gap:3px">${shots.map((s) => `<img style="width:100%" src="data:image/jpeg;base64,${s}">`).join("")}</body>`);
    mkdirSync(sheets, { recursive: true });
    await sheet.screenshot({ path: path.join(sheets, `${id.replaceAll("/", "__")}.jpg`), type: "jpeg", quality: 75 });
    await sheet.close();
  }
}
await browser.close();
server.close();
console.log(`${ids.length - failed}/${ids.length} ok`);
process.exit(failed ? 1 : 0);
