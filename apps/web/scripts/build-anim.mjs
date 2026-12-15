// Turn content/**/<lesson>.anim.js into HyperFrames pages under public/anim/ (generated, not committed).
import { copyFileSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const content = path.resolve(web, "../../content");
const out = path.join(web, "public/anim");
const player = path.dirname(createRequire(import.meta.url).resolve("@hyperframes/player"));

rmSync(out, { recursive: true, force: true });
mkdirSync(path.join(out, "_"), { recursive: true });
for (const f of ["kit.js", "kit.css"]) copyFileSync(path.join(web, "anim-kit", f), path.join(out, "_", f));
copyFileSync(path.join(player, "hyperframe.runtime.iife.js"), path.join(out, "_", "hyperframe.runtime.iife.js"));

const ids = [];
for (const file of readdirSync(content, { recursive: true }).filter((f) => f.endsWith(".anim.js")).sort()) {
  const id = file.slice(0, -".anim.js".length).split(path.sep).join("/");
  const up = "../".repeat(id.split("/").length - 1);
  const page = path.join(out, `${id}.html`);
  mkdirSync(path.dirname(page), { recursive: true });
  writeFileSync(page, `<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>${id}</title><link rel="stylesheet" href="${up}_/kit.css"></head>
<body>
<div id="root"></div>
<script src="${up}_/kit.js"></script>
<script>
${readFileSync(path.join(content, file), "utf8")}
</script>
<script src="${up}_/hyperframe.runtime.iife.js"></script>
</body>
</html>
`);
  ids.push(id);
}
writeFileSync(path.join(out, "index.json"), JSON.stringify(ids));
console.log(`built ${ids.length} animations`);
