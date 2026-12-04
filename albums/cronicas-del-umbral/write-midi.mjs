import { readdirSync } from "node:fs";
import { spawnSync } from "node:child_process";
const files = readdirSync(new URL("./out/cmd", import.meta.url)).filter(f => f.endsWith(".json"));
for (const file of files) {
  const rel = `albums/cronicas-del-umbral/out/cmd/${file}`;
  const r = spawnSync(process.execPath, ["bin/reaper-manager.js", "send", rel, "--timeout", "120000"], { encoding: "utf8" });
  let msg = "sin respuesta JSON";
  try { const j = JSON.parse(r.stdout.slice(r.stdout.indexOf("{"))); msg = j.ok ? `OK · ${j.data.items?.length ?? 0} ítems` : j.error; } catch { msg = `${r.stdout}${r.stderr}`.slice(0,300); }
  console.log(`${file}: ${msg}`);
  if (r.status !== 0 || /\"ok\"\s*:\s*false/.test(r.stdout)) process.exitCode = 2;
}
