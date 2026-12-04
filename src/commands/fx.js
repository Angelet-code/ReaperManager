import { buildTrackFilter } from "../core/filters.js";
import { CommandError } from "../core/errors.js";
import { parseSwitch } from "../core/values.js";
import { resolvePlugin } from "../plugin-cache.js";

export function buildAddFxCommand({ contains, selected = false, fx, aliases, pluginEntries }) {
  const resolvedFx = resolvePlugin(fx, { aliases, entries: pluginEntries });
  return {
    type: "add_fx_to_tracks",
    filter: buildTrackFilter({ contains, selected }, "FX target"),
    fx: resolvedFx
  };
}

export function buildRemoveFxCommand({ contains, selected = false, all = false }) {
  return {
    type: "remove_fx_from_tracks",
    filter: buildTrackFilter({ contains, selected, all }, "remove-fx target")
  };
}

export function buildFxBypassCommand(options) {
  const state = parseSwitch(options.state ?? options.bypass ?? "toggle", "fx bypass state");
  return {
    type: "set_fx_bypass",
    filter: buildTrackFilter(options, "FX bypass target"),
    fxContains: options.fx || options.plugin || null,
    state
  };
}

// Track filter for read-only FX commands: --master, or the usual filters, defaulting to every track.
function fxTargetFilter(options, label) {
  if (options.master) return { type: "master" };
  const any = options.all || options.selected || options.contains || options.allAudio || options["all-audio"];
  const filter = any ? buildTrackFilter(options, label) : { type: "all" };
  if (filter.type === "all") filter.includeMaster = true;
  return filter;
}

function fxSelector(options) {
  const slot = options.slot === undefined ? null : Number(options.slot);
  if (slot !== null && !(Number.isInteger(slot) && slot >= 1)) throw new CommandError("--slot must be a 1-based FX slot number.");
  return { fxContains: options.fx || options.plugin || null, slot };
}

export function buildFxListCommand(options = {}) {
  return { type: "list_track_fx", filter: fxTargetFilter(options, "fx-list target"), ...fxSelector(options) };
}

export function buildFxParamsCommand(options = {}) {
  const selector = fxSelector(options);
  if (!selector.fxContains && selector.slot === null) throw new CommandError("Pass --fx <plugin text> or --slot N.");
  const limit = options.limit === undefined ? 200 : Number(options.limit);
  return {
    type: "get_fx_params",
    filter: fxTargetFilter(options, "fx-params target"),
    ...selector,
    param: options.param ? String(options.param) : null,
    limit
  };
}

export function buildFxSetCommand(options = {}) {
  const selector = fxSelector(options);
  if (!selector.fxContains && selector.slot === null) throw new CommandError("Pass --fx <plugin text> or --slot N.");
  const paramIndex = options["param-index"] ?? options.paramIndex;
  if (!options.param && paramIndex === undefined) throw new CommandError("Pass --param <name> or --param-index N.");
  const hasValue = options.value !== undefined && options.value !== true;
  const normalized = options.normalized ?? options.norm;
  if (hasValue === (normalized !== undefined)) throw new CommandError("Pass exactly one of --value <display value> or --normalized 0..1.");
  if (normalized !== undefined && !(Number(normalized) >= 0 && Number(normalized) <= 1)) throw new CommandError("--normalized must be between 0 and 1.");
  const filter = options.master ? { type: "master" } : buildTrackFilter(options, "fx-set target");
  return {
    type: "set_fx_param",
    filter,
    ...selector,
    param: options.param ? String(options.param) : null,
    paramIndex: paramIndex === undefined ? null : Number(paramIndex),
    value: hasValue ? String(options.value) : null,
    normalized: normalized === undefined ? null : Number(normalized)
  };
}
