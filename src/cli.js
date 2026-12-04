import fs from "node:fs";
import path from "node:path";
import {
  buildAddFxCommand,
  buildAdjustVolumeCommand,
  buildAutoBalanceCommand,
  buildColorTracksCommand,
  buildCloseProjectCommand,
  buildCopyBalanceCommand,
  buildCreateReturnsCommand,
  buildCreateTracksCommand,
  buildDeleteTracksCommand,
  buildDetectArrangementCommand,
  buildFolderCommand,
  buildFxBypassCommand,
  buildFxListCommand,
  buildFxParamsCommand,
  buildFxSetCommand,
  buildGainStageCommand,
  buildInspectProjectCommand,
  buildItemVolumeCommand,
  buildListProjectsCommand,
  buildPanCommand,
  buildQuantizePlucksCommand,
  buildRemoveFxCommand,
  buildRenameCommand,
  buildRockTemplateCommand,
  buildRouteToBusCommand,
  buildSendVolumeCommand,
  buildSwitchProjectCommand,
  buildSelectTracksCommand,
  buildSelectItemsCommand,
  buildSeparateSibilantsCommand,
  buildTrackStateCommand,
  buildUndoCommand,
  buildVocalLevelCommand,
  normalizeCommand
} from "./commands.js";
import { inferRootFromChatRequest, processChatRequestFile, runChatText } from "./chat.js";
import { enqueueCommand, readStatus, waitForResponse } from "./client.js";
import { install } from "./installer.js";
import { loadPluginEntries, writePluginCache } from "./plugin-cache.js";
import { loadPreferences, savePreferences } from "./preferences.js";
import { parseNatural } from "./natural.js";
import { pluginCachePath, reaperResourcePath, workspaceRoot } from "./paths.js";
import { prepareReferenceHierarchy } from "./reference-stems.js";
import { runDeclip } from "./declip.js";
import { runProximityDetect } from "./proximity.js";
import { runToolToReport } from "./tools.js";
import { musicProfiles, musicResolve } from "./commands/music.js";

export async function main(argv) {
  const [command, ...rest] = argv;
  const root = workspaceRoot();

  switch (command) {
    case "install":
      return printInstallReport(install({ root }));
    case "status":
      return printJson(readStatus(root));
    case "inspect-project":
      return inspectProjectCommand(rest, root);
    case "detect-arrangement":
      return detectArrangementCommand(rest, root);
    case "auto-balance":
      return autoBalanceCommand(rest, root);
    case "scan-plugins":
      return printJson({
        resourcePath: reaperResourcePath(),
        pluginCachePath: pluginCachePath(root),
        count: writePluginCache(root).length
      });
    case "prefs":
      return prefsCommand(rest, root);
    case "send":
      return sendCommand(rest, root);
    case "ask":
      return askCommand(rest, root);
    case "chat":
      return chatCommand(rest, root);
    case "color":
      return colorCommand(rest, root);
    case "returns":
      return returnsCommand(rest, root);
    case "add-fx":
      return addFxCommand(rest, root);
    case "remove-fx":
      return removeFxCommand(rest, root);
    case "delete-tracks":
      return deleteTracksCommand(rest, root);
    case "select":
    case "select-tracks":
      return selectTracksCommand(rest, root);
    case "select-items":
      return selectItemsCommand(rest, root);
    case "volume":
      return volumeCommand(rest, root);
    case "pan":
      return panCommand(rest, root);
    case "copy-balance":
    case "copy-track-balance":
      return copyBalanceCommand(rest, root);
    case "send-volume":
      return sendVolumeCommand(rest, root);
    case "item-volume":
      return itemVolumeCommand(rest, root);
    case "gain-stage":
      return gainStageCommand(rest, root);
    case "quantize-plucks":
      return quantizePlucksCommand(rest, root);
    case "separate-sibilants":
      return separateSibilantsCommand(rest, root);
    case "vocal-level":
      return vocalLevelCommand(rest, root);
    case "declip":
      return declipCommand(rest, root);
    case "proximity-detect":
      return proximityDetectCommand(rest, root);
    case "tool":
      return toolCommand(rest, root);
    case "track-state":
      return trackStateCommand(rest, root);
    case "rename":
      return renameCommand(rest, root);
    case "create-tracks":
      return createTracksCommand(rest, root);
    case "folder":
      return folderCommand(rest, root);
    case "route-to-bus":
      return routeToBusCommand(rest, root);
    case "fx-list":
      return runBuiltCommand(buildFxListCommand(parseOptions(rest)), root, parseOptions(rest));
    case "fx-params":
      return runBuiltCommand(buildFxParamsCommand(parseOptions(rest)), root, parseOptions(rest));
    case "fx-set":
      return runBuiltCommand(buildFxSetCommand(parseOptions(rest)), root, parseOptions(rest));
    case "fx-bypass":
      return fxBypassCommand(rest, root);
    case "rock-template":
      return rockTemplateCommand(rest, root);
    case "ping":
      return runBuiltCommand({ type: "ping" }, root);
    case "shutdown":
      return runBuiltCommand({ type: "shutdown" }, root);
    case "reload":
      return runBuiltCommand({ type: "reload_modules" }, root);
    case "undo":
      return undoCommand(rest, root);
    case "projects":
      return runBuiltCommand(buildListProjectsCommand(), root, parseOptions(rest));
    case "switch-project":
      return switchProjectCommand(rest, root);
    case "close-project":
      return closeProjectCommand(rest, root);
    case "swing":
      return swingCommand(rest, root);
    case "humanize":
      return humanizeCommand(rest, root);
    case "lock":
      return lockCommand(rest, root);
    case "music":
      return musicCommand(rest);
    case undefined:
    case "help":
    case "--help":
    case "-h":
      return printHelp();
    default:
      throw new Error(`Unknown command "${command}". Run "reaper-manager help".`);
  }
}

function commonContext(root) {
  const prefs = loadPreferences(root);
  return {
    prefs,
    aliases: prefs.aliases,
    pluginEntries: loadPluginEntries(root)
  };
}

async function sendCommand(args, root) {
  const options = parseOptions(args);
  const raw = options._.join(" ");
  const command = readCommandJson(raw);
  return runBuiltCommand(normalizeCommand(command, commonContext(root)), root, options);
}

async function askCommand(args, root) {
  const options = parseOptions(args);
  const text = options._.join(" ");
  const context = commonContext(root);
  return runBuiltCommand(parseNatural(text, context), root, options);
}

async function chatCommand(args, root) {
  const options = parseOptions(args);
  const chatRoot = options.request ? inferRootFromChatRequest(options.request) || root : root;
  const response = options.request
    ? await processChatRequestFile(options.request, { root: chatRoot, timeout: options.timeout })
    : await runChatText(options._.join(" "), { root: chatRoot, timeout: options.timeout });
  printJson(response);
}

async function inspectProjectCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildInspectProjectCommand(options), root, options);
}

async function detectArrangementCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildDetectArrangementCommand(options), root, {
    ...options,
    timeout: options.timeout || 180000
  });
}

async function autoBalanceCommand(args, root) {
  const options = parseOptions(args);
  const inspectResponse = await runCommandForResponse(buildInspectProjectCommand(), root, {
    timeout: options.inspectTimeout || options["inspect-timeout"] || options.timeout || 60000
  });
  if (!inspectResponse.ok) throw new Error(inspectResponse.error || "inspect-project failed.");

  const referenceHierarchy = prepareReferenceHierarchy(inspectResponse.data, {
    force: Boolean(options.forceStems || options["force-stems"]),
    stemModel: options.stemModel || options["stem-model"] || options.model,
    demucsPython: options.demucsPython || options["demucs-python"] || options.python,
    stemTimeout: options.stemTimeout || options["stem-timeout"],
    sampleStride: options.sampleStride || options["sample-stride"],
    topWindowPercent: options.topWindowPercent || options["top-window-percent"],
    windowMs: options.windowMs || options["window-ms"],
    silenceDb: options.silenceDb || options["silence-db"]
  });

  return runBuiltCommand(
    buildAutoBalanceCommand({ ...options, referenceHierarchy, balanceSections: referenceHierarchy.projectSections }),
    root,
    options
  );
}

async function returnsCommand(args, root) {
  const options = parseOptions(args);
  const context = commonContext(root);
  return runBuiltCommand(
    buildCreateReturnsCommand({
      count: options.count || options.n || 1,
      fx: options.fx || options.plugin || "RVerb",
      from: options.from,
      prefs: context.prefs,
      aliases: context.aliases,
      pluginEntries: context.pluginEntries
    }),
    root,
    options
  );
}

async function addFxCommand(args, root) {
  const options = parseOptions(args);
  const context = commonContext(root);
  return runBuiltCommand(
    buildAddFxCommand({
      contains: options.contains,
      selected: Boolean(options.selected),
      fx: options.fx || options.plugin,
      aliases: context.aliases,
      pluginEntries: context.pluginEntries
    }),
    root,
    options
  );
}

async function removeFxCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildRemoveFxCommand(options), root, options);
}

async function deleteTracksCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildDeleteTracksCommand(options), root, options);
}

async function selectTracksCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildSelectTracksCommand(options), root, options);
}

async function selectItemsCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildSelectItemsCommand(options), root, options);
}

async function volumeCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildAdjustVolumeCommand(options), root, options);
}

async function panCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildPanCommand(options), root, options);
}

async function copyBalanceCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildCopyBalanceCommand(options), root, options);
}

async function sendVolumeCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildSendVolumeCommand(options), root, options);
}

async function itemVolumeCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildItemVolumeCommand(options), root, options);
}

async function gainStageCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildGainStageCommand(options), root, options);
}

async function quantizePlucksCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildQuantizePlucksCommand(options), root, options);
}

async function separateSibilantsCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildSeparateSibilantsCommand(options), root, options);
}

async function vocalLevelCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildVocalLevelCommand(options), root, options);
}

async function declipCommand(args, root) {
  const options = parseOptions(args);
  const request = (command) => runCommandForResponse(normalizeCommand(command), root, { timeout: options.timeout || 120000 });
  return printJson(await runDeclip(options, { request }));
}

async function proximityDetectCommand(args, root) {
  const options = parseOptions(args);
  const request = (command) => runCommandForResponse(normalizeCommand(command), root, { timeout: options.timeout || 120000 });
  return printJson(await runProximityDetect(options, { request }));
}

// Entry point for the REAPER "Herramientas" menu: always writes --report, never throws.
async function toolCommand(args, root) {
  const options = parseOptions(args);
  const request = (command) => runCommandForResponse(normalizeCommand(command), root, { timeout: options.timeout || 300000 });
  return printJson(await runToolToReport(options._[0], options.report, request));
}

async function trackStateCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildTrackStateCommand(options), root, options);
}

async function renameCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildRenameCommand(options), root, options);
}

async function createTracksCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildCreateTracksCommand(options), root, options);
}

async function folderCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildFolderCommand(options), root, options);
}

async function routeToBusCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildRouteToBusCommand(options), root, options);
}

async function fxBypassCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildFxBypassCommand(options), root, options);
}

async function rockTemplateCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildRockTemplateCommand(options), root, options);
}

// Track selection for swing/humanize: --tracks "KICK,SNARE" (exact names) or --contains HATS.
// --skip "12.48-13,24.48-25": bar ranges (1-based, fractional) the feel commands leave untouched.
const feelSkip = (options) => (options.skip ? String(options.skip).split(",").map((r) => r.split("-").map(Number)) : undefined);
const feelTracks = (options) => (options.tracks ? String(options.tracks).split(",").map((t) => t.trim()).filter(Boolean) : undefined);

// swing --amount 58 [--grid 8|16] [--tracks A,B | --contains HATS] [--quantize] [--skip 12.48-13]: MPC-style swing on the written MIDI.
async function swingCommand(args, root) {
  const options = parseOptions(args);
  const grid = Number(options.grid || 16);
  if (![8, 16].includes(grid)) throw new Error("--grid must be 8 or 16.");
  const amount = Number(options.amount || options._[0] || 58);
  if (!(amount >= 50 && amount <= 75)) throw new Error("--amount must be between 50 and 75 (%).");
  return runBuiltCommand({
    type: "swing_midi", amount, grid: grid === 16 ? 0.25 : 0.5,
    tracks: feelTracks(options), contains: options.contains,
    skip: feelSkip(options),
    quantize: Boolean(options.quantize), keep: options.keep === undefined ? undefined : Number(options.keep)
  }, root, options);
}

// humanize --contains SNARE --offset 8 --timing 5 --drift 3 --velocity 6: per-track feel on the written MIDI.
async function humanizeCommand(args, root) {
  const options = parseOptions(args);
  if (!options.contains && !options.tracks && !options.all) throw new Error("Pass --tracks A,B, --contains <track text> or --all.");
  return runBuiltCommand({
    type: "humanize_midi",
    tracks: feelTracks(options),
    contains: options.all ? undefined : options.contains,
    offset_ms: Number(options.offset || 0),
    timing_ms: Number(options.timing || 0),
    drift_ms: Number(options.drift || 0),
    velocity: Number(options.velocity || 0),
    seed: Number(options.seed || 1)
  }, root, options);
}

// lock --tracks BASS --to KICK [--window 45] [--offset 2]: put a part exactly on another part's real (swung, humanized) timing.
async function lockCommand(args, root) {
  const options = parseOptions(args);
  if (!options.to) throw new Error("Pass --to <guide track>.");
  if (!options.contains && !options.tracks) throw new Error("Pass --tracks A,B or --contains <track text>.");
  return runBuiltCommand({
    type: "lock_midi",
    to: options.to,
    tracks: feelTracks(options),
    contains: options.contains,
    window_ms: options.window === undefined ? undefined : Number(options.window),
    offset_ms: Number(options.offset || 0),
    skip: feelSkip(options)
  }, root, options);
}

// music profiles [--assumed] | music resolve --profile <lib/patch>: music engine profile data (no REAPER).
function musicCommand(args) {
  const [sub, ...rest] = args;
  const options = parseOptions(rest);
  if (sub === "profiles") return printJson(musicProfiles({ assumedOnly: Boolean(options.assumed) }));
  if (sub === "resolve") return printJson(musicResolve(options));
  throw new Error('music: use "music profiles [--assumed]" or "music resolve --profile <library/patch>".');
}

async function undoCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildUndoCommand({ count: options.count || options._[0] || 1 }), root, options);
}

function projectTabOptions(options) {
  const positional = options._?.[0];
  const index = options.index ?? (positional !== undefined && /^\d+$/.test(String(positional)) ? positional : undefined);
  const name = options.name ?? (index === undefined ? positional : undefined);
  return { index, name: typeof name === "string" ? name : undefined };
}

async function switchProjectCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildSwitchProjectCommand(projectTabOptions(options)), root, options);
}

async function closeProjectCommand(args, root) {
  const options = parseOptions(args);
  const command = buildCloseProjectCommand({ ...projectTabOptions(options), save: options.save === true });
  return runBuiltCommand(command, root, options);
}

async function colorCommand(args, root) {
  const options = parseOptions(args);
  return runBuiltCommand(buildColorTracksCommand(options), root, options);
}

async function runBuiltCommand(command, root, options = {}) {
  const response = await runCommandForResponse(command, root, options);
  if (options.wait === false || options["no-wait"]) return;
  printJson(response);
}

async function runCommandForResponse(command, root, options = {}) {
  const id = enqueueCommand(command, { root });
  console.log(`Queued ${id}: ${command.type}`);
  if (options.wait === false || options["no-wait"]) return null;

  return waitForResponse(id, {
    root,
    timeoutMs: Number(options.timeout || 60000)
  });
}

function prefsCommand(args, root) {
  const [subcommand, key, value] = args;
  const prefs = loadPreferences(root);

  if (!subcommand || subcommand === "get") {
    return printJson(prefs);
  }

  if (subcommand === "set") {
    if (key !== "defaultSendSource") {
      throw new Error("Supported preference: defaultSendSource");
    }
    if (!["selected", "none", "all-audio", "null"].includes(value)) {
      throw new Error("defaultSendSource must be selected, none, all-audio, or null.");
    }
    prefs.defaultSendSource = value === "null" ? null : value;
    savePreferences(root, prefs);
    return printJson(prefs);
  }

  throw new Error(`Unknown prefs command "${subcommand}".`);
}

function readCommandJson(raw) {
  if (!raw) throw new Error("Missing JSON command.");
  if (fs.existsSync(raw)) {
    return JSON.parse(fs.readFileSync(raw, "utf8"));
  }
  return JSON.parse(raw);
}

export function parseOptions(args) {
  const out = { _: [] };
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (!arg.startsWith("--")) {
      out._.push(arg);
      continue;
    }

    const eq = arg.indexOf("=");
    if (eq !== -1) {
      out[arg.slice(2, eq)] = arg.slice(eq + 1);
      continue;
    }

    const key = arg.slice(2);
    const next = args[i + 1];
    if (!next || next.startsWith("--")) {
      out[key] = true;
    } else {
      out[key] = next;
      i += 1;
    }
  }
  return out;
}

function printInstallReport(report) {
  printJson(report);
}

function printJson(data) {
  console.log(JSON.stringify(data, null, 2));
}

function printHelp() {
  const bin = path.join(".", "bin", "reaper-manager.js");
  console.log(`Usage:
  node ${bin} install
  node ${bin} status
  node ${bin} inspect-project
  node ${bin} detect-arrangement
  node ${bin} auto-balance --genre pop-rock --stem-model htdemucs_6s --preview
  node ${bin} color --contains CLICK --color red
  node ${bin} returns --count 2 --fx RVerb --from selected
  node ${bin} add-fx --selected --fx RVerb
  node ${bin} remove-fx --all
  node ${bin} delete-tracks --selected
  node ${bin} select-tracks --contains FLAUTA
  node ${bin} select-items --selected-tracks
  node ${bin} select-items --contains VOX
  node ${bin} volume --all --db -3
  node ${bin} pan --selected --pan L35
  node ${bin} copy-balance --from "DRUMS 2" --to "DRUMS SOFT"
  node ${bin} send-volume --selected --dest Reverb --db 2
  node ${bin} item-volume --selected --db -3
  node ${bin} gain-stage --all-items
  node ${bin} quantize-plucks --selected-items --preview
  node ${bin} separate-sibilants --selected-items --preview
  node ${bin} vocal-level --selected-items --preview
  node ${bin} declip --preview
  node ${bin} declip
  node ${bin} declip --item --keep 0.8 --slew-db 1.5
  node ${bin} proximity-detect --preview
  node ${bin} proximity-detect
  node ${bin} proximity-detect --fix
  node ${bin} proximity-detect --fix --replace-envelope --amount 0.7 --fade-ms 30
  node ${bin} proximity-detect --fix --render
  node ${bin} reload
  node ${bin} vocal-level --selected-items --replace-envelope
  node ${bin} track-state --contains VOX --mute on
  node ${bin} rename --contains CLICK --prefix REF_
  node ${bin} create-tracks --count 2 --name FX
  node ${bin} folder --selected --name DRUMS
  node ${bin} route-to-bus --selected --bus DRUMS --disable-main
  node ${bin} fx-bypass --selected --fx RVerb --state toggle
  node ${bin} fx-list [--contains VOX | --selected | --master] [--fx Pro-C]
  node ${bin} fx-params --contains VOX --fx Pro-C [--param thresh] [--slot 2] [--limit 200]
  node ${bin} fx-set --contains VOX --fx Pro-C --param Threshold --value "-18 dB"
  node ${bin} fx-set --master --slot 1 --param-index 3 --normalized 0.5
  node ${bin} undo --count 1
  node ${bin} projects
  node ${bin} switch-project --index 2
  node ${bin} switch-project --name "La Forja"
  node ${bin} close-project --index 2 [--save]
  node ${bin} music profiles --assumed
  node ${bin} music resolve --profile swam/flute-3
  node ${bin} rock-template
  node ${bin} ask "Coloreame todas las pistas que contengan la palabra CLICK de rojo"
  node ${bin} chat "baja guitarras 1 dB"
  node ${bin} prefs set defaultSendSource selected
`);
}
