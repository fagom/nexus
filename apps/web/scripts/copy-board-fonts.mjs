// Serve Excalidraw's fonts ourselves: without this it fetches them from a public CDN. Generated, not committed.
import { cpSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const out = path.join(web, "public/excalidraw");

rmSync(out, { recursive: true, force: true });
cpSync(path.join(web, "node_modules/@excalidraw/excalidraw/dist/prod/fonts"), path.join(out, "fonts"), { recursive: true });
