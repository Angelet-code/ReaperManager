import { readFileSync, writeFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
const patch = JSON.parse(readFileSync(new URL("./out/patches.json", import.meta.url), "utf8"));
const names = Object.keys(patch);
const start = Number(process.argv[2] || 0), end = Number(process.argv[3] || names.length);
for (const track of names.slice(start, end)) {
  const file = new URL(`./out/load-${track.replace(/[^A-Z0-9]+/gi,"_")}.json`, import.meta.url);
  const spec = patch[track].startsWith("VST3") ? { type:"add_track_fx", track, fx:"Ample Guitar L" } : { type:"load_patch", track, name:patch[track], replace:true };
  writeFileSync(file, JSON.stringify(spec));
  const relative = `albums/cronicas-del-umbral/out/load-${track.replace(/[^A-Z0-9]+/gi,"_")}.json`;
  const r = spawnSync(process.execPath, ["bin/reaper-manager.js", "send", relative, "--timeout", "120000"], { encoding:"utf8" });
  console.log(`\n### ${track}\n${r.stdout}${r.stderr}`);
  if (r.status !== 0 || /\"ok\"\s*:\s*false/.test(r.stdout)) process.exitCode = 2;
}
