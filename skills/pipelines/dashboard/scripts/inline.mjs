import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const dist = fileURLToPath(new URL("../dist/", import.meta.url));
const scripts = readdirSync(join(dist, "assets")).filter(f => f.endsWith(".js"));
if (scripts.length !== 1) throw new Error(`expected one script chunk, found ${scripts.length}: the file would not open without a server`);
let html = readFileSync(join(dist, "index.html"), "utf8");
html = html.replace(/<script type="module" crossorigin src="\.\/([^"]+)"><\/script>/g, (_, file) =>
  `<script type="module">${readFileSync(join(dist, file), "utf8").replace(/<\/script/gi, "<\\/script")}</script>`);
html = html.replace(/<link rel="stylesheet" crossorigin href="\.\/([^"]+)">/g, (_, file) =>
  `<style>${readFileSync(join(dist, file), "utf8")}</style>`);
if (/src="\.\/assets|href="\.\/assets/.test(html)) throw new Error("an asset was not inlined; check dist/index.html");
writeFileSync(join(dist, "dashboard.html"), html);
console.log(`wrote ${join(dist, "dashboard.html")} (${Math.round(html.length / 1024)} KB), one file that opens without a server`);
