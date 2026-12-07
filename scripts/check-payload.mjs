#!/usr/bin/env node
// Check replace_midi payloads already on disk (read-only): the out/ folder of a piece, its cmd/ folder or
// single command files. Same check as writeBridgeFiles (src/music/core/payload.js), without the comparison
// against the performed notes, which only the generator has.
//
//   node scripts/check-payload.mjs pieces/el-jardin-del-viento/out albums/cronicas-del-umbral/out
//   node scripts/check-payload.mjs album-work/out --ks "TIMP=36,38" --max 200
//   node scripts/check-payload.mjs some/out --json
//
// --ks "TRACK=p1,p2;OTHER=p3"  keyswitch pitches per track (to check they do not share a pulse with their note)
// --max N                      lines listed per folder (default 100)      --json  the full report as JSON
// Exit code: 0 clean, 1 errors found, 2 wrong usage.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { checkPayload, formatPayloadReport } from "../src/music/index.js";

const args = process.argv.slice(2);
const flag = (name) => { const i = args.indexOf(name); return i < 0 ? undefined : args.splice(i, 2)[1]; };
const json = args.includes("--json");
if (json) args.splice(args.indexOf("--json"), 1);
const max = Number(flag("--max") ?? 100);
const ksArg = flag("--ks");
const keyswitches = ksArg ? Object.fromEntries(ksArg.split(";").map((part) => {
  const [track, list] = part.split("=");
  return [track.trim(), (list || "").split(",").map(Number)];
})) : undefined;
if (!args.length || !Number.isFinite(max) || (keyswitches && Object.values(keyswitches).some((l) => l.some((p) => !Number.isInteger(p))))) {
  console.error("usage: node scripts/check-payload.mjs <out folder | cmd folder | command.json>... [--ks \"TRACK=36,38;OTHER=0\"] [--max N] [--json]");
  process.exit(2);
}

const readJson = (file) => JSON.parse(readFileSync(file, "utf8"));
let failed = false;
const all = [];
for (const arg of args) {
  const target = resolve(arg);
  if (!existsSync(target)) { console.error(`${arg}: not found`); process.exit(2); }
  const isDir = statSync(target).isDirectory();
  const cmdDir = !isDir ? dirname(target) : existsSync(join(target, "cmd")) ? join(target, "cmd") : target;
  const files = isDir ? readdirSync(cmdDir).filter((f) => f.endsWith(".json")).map((f) => join(cmdDir, f)) : [target];
  const midi = {};
  for (const file of files) {
    const command = readJson(file);
    if (command?.type === "replace_midi" && command.track) midi[command.track] = command.midi;
  }
  if (!Object.keys(midi).length) { console.error(`${arg}: no replace_midi commands`); process.exit(2); }
  const buildFile = [join(cmdDir, "build.json"), join(dirname(cmdDir), "build.json")].find((f) => existsSync(f));
  const build = buildFile ? readJson(buildFile) : undefined;
  const report = checkPayload(midi, { build, keyswitches });
  if (report.errors.length) failed = true;
  all.push({ path: arg, build: buildFile ?? null, ...report });
  if (json) continue;
  const c = report.counts;
  console.log(`${arg}: ${c.tracks} tracks, ${c.items} items, ${c.notes} notes, ${c.cc} controller events — ${report.errors.length} errors, ${report.warnings.length} warnings`);
  for (const line of formatPayloadReport(report, { max })) console.log(`  ${line}`);
  for (const s of report.skipped) console.log(`  not checked: ${s}`);
}
if (json) console.log(JSON.stringify(all, null, 2));
process.exitCode = failed ? 1 : 0;
