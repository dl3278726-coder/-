// Подготовка web-ассетов для Capacitor: синхронизация www/ из ../preview и ../assets.
// Запуск: npm run build (в CI вызывается перед npx cap sync).
import { cpSync, mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const appRoot = join(here, "..");
const repoRoot = join(appRoot, "..");
const www = join(appRoot, "www");

const htmlSrc = join(repoRoot, "preview", "index.html");
const artSrc = join(repoRoot, "assets", "art");

if (!existsSync(htmlSrc)) {
  console.error("Не найден preview/index.html — собрать невозможно:", htmlSrc);
  process.exit(1);
}

mkdirSync(www, { recursive: true });
mkdirSync(join(www, "assets", "art"), { recursive: true });

let html = readFileSync(htmlSrc, "utf8");
html = html.replaceAll("../assets/art/", "assets/art/");
writeFileSync(join(www, "index.html"), html);

for (const name of ["hero.jpg", "card_back.jpg"]) {
  cpSync(join(artSrc, name), join(www, "assets", "art", name));
}

console.log("Android assets prepared in", www);
