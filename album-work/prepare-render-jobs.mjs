import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL(".", import.meta.url));
const out = join(root, "out", "render");
const target = join(root, "render-jobs");
mkdirSync(target, { recursive: true });
const ascii = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[–—]/g, "-").replace(/[·]/g, "-").replace(/[^A-Za-z0-9_.() -]+/g, "").replace(/\s+/g, " ").trim();
const manifest = [];
const harmony = JSON.parse(readFileSync(join(root, "01-armonia.json"), "utf8"));
for (const section of harmony.sections) {
  const source = JSON.parse(readFileSync(join(out, `section-${section.id}.json`), "utf8"));
  const name = ascii(`${section.id} ${section.name}`);
  const job = { ...source, name };
  const file = `section-${section.id}.json`;
  writeFileSync(join(target, file), JSON.stringify(job, null, 2));
  manifest.push({ kind: "section", id: section.id, file, from: job.from_bar, to: job.to_bar, name });
}
for (const movement of harmony.movements) {
  const source = JSON.parse(readFileSync(join(out, `movement-${movement.id}.json`), "utf8"));
  const name = ascii(`${movement.id} - ${movement.title}`);
  const job = { ...source, name };
  const file = `movement-${movement.id}.json`;
  writeFileSync(join(target, file), JSON.stringify(job, null, 2));
  manifest.push({ kind: "movement", id: movement.id, file, from: job.from_bar, to: job.to_bar, name });
}
for (const id of ["full", "stems-full"]) {
  const file = `${id}.json`;
  const job = JSON.parse(readFileSync(join(out, file), "utf8"));
  writeFileSync(join(target, file), JSON.stringify(job, null, 2));
  manifest.push({ kind: id, id, file, from: job.from_bar, to: job.to_bar, name: job.name });
}
writeFileSync(join(target, "manifest.json"), JSON.stringify(manifest, null, 2));
console.log(`Prepared ${manifest.length} ASCII render jobs`);
