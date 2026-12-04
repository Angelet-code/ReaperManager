-- Plugin (track FX) inspection and parameter control: fx-list, fx-params, fx-set.
local M = {}
local core = require("rm_core")
local track_name = core.track_name
local collect_tracks = core.collect_tracks
local lower = core.lower

local function fx_tracks(filter)
  if filter and filter.type == "master" then return { reaper.GetMasterTrack(0) } end
  local tracks = collect_tracks(filter)
  if filter and filter.type == "all" and filter.includeMaster then
    local master = reaper.GetMasterTrack(0)
    if reaper.TrackFX_GetCount(master) > 0 then table.insert(tracks, 1, master) end
  end
  return tracks
end

local function track_label(track)
  if track == reaper.GetMasterTrack(0) then return "MASTER" end
  return track_name(track)
end

local function fx_names(track, fx)
  local _, shown = reaper.TrackFX_GetFXName(track, fx, "")
  local original = shown
  if reaper.TrackFX_GetNamedConfigParm then
    local ok, name = reaper.TrackFX_GetNamedConfigParm(track, fx, "fx_name")
    if ok and name ~= "" then original = name end
  end
  return shown, original
end

local function fx_summary(track, fx)
  local shown, original = fx_names(track, fx)
  local _, preset = reaper.TrackFX_GetPreset(track, fx, "")
  local summary = {
    slot = fx + 1,
    name = shown,
    enabled = reaper.TrackFX_GetEnabled(track, fx),
    offline = reaper.TrackFX_GetOffline(track, fx),
    preset = (preset ~= "" and preset) or nil,
    params = reaper.TrackFX_GetNumParams(track, fx)
  }
  if original ~= shown then summary.plugin = original end
  return summary
end

-- FX on a track matching the --fx text or --slot (1-based). Returns a list of 0-based indices.
local function matching_fx(track, command)
  local out = {}
  local count = reaper.TrackFX_GetCount(track)
  if command.slot then
    local index = math.floor(tonumber(command.slot)) - 1
    if index >= 0 and index < count then out[1] = index end
    return out
  end
  local needle = command.fxContains and lower(command.fxContains) or nil
  for fx = 0, count - 1 do
    local shown, original = fx_names(track, fx)
    if not needle or lower(shown):find(needle, 1, true) or lower(original):find(needle, 1, true) then
      out[#out + 1] = fx
    end
  end
  return out
end

local function param_info(track, fx, p)
  local _, name = reaper.TrackFX_GetParamName(track, fx, p, "")
  local _, formatted = reaper.TrackFX_GetFormattedParamValue(track, fx, p, "")
  return {
    index = p + 1,
    name = name,
    value = formatted,
    normalized = math.floor(reaper.TrackFX_GetParamNormalized(track, fx, p) * 10000 + 0.5) / 10000
  }
end

local function find_params(track, fx, wanted)
  local needle = lower(wanted)
  local exact, partial = {}, {}
  for p = 0, reaper.TrackFX_GetNumParams(track, fx) - 1 do
    local _, name = reaper.TrackFX_GetParamName(track, fx, p, "")
    local lname = lower(name)
    if lname == needle then exact[#exact + 1] = p
    elseif lname:find(needle, 1, true) then partial[#partial + 1] = p end
  end
  if #exact > 0 then return exact end
  return partial
end

local function command_list_fx(command)
  local result = {}
  local total = 0
  for _, track in ipairs(fx_tracks(command.filter)) do
    local list = {}
    for _, fx in ipairs(matching_fx(track, command)) do
      list[#list + 1] = fx_summary(track, fx)
    end
    if #list > 0 or not command.fxContains then
      result[#result + 1] = { track = track_label(track), fx = list }
      total = total + #list
    end
  end
  return { tracks = result, fx_count = total }
end

local function command_get_fx_params(command)
  local limit = math.floor(tonumber(command.limit) or 200)
  local result = {}
  for _, track in ipairs(fx_tracks(command.filter)) do
    for _, fx in ipairs(matching_fx(track, command)) do
      local entry = fx_summary(track, fx)
      entry.track = track_label(track)
      local list = {}
      local matched = 0
      local needle = command.param and lower(command.param) or nil
      for p = 0, reaper.TrackFX_GetNumParams(track, fx) - 1 do
        local _, name = reaper.TrackFX_GetParamName(track, fx, p, "")
        if not needle or lower(name):find(needle, 1, true) then
          matched = matched + 1
          if #list < limit then list[#list + 1] = param_info(track, fx, p) end
        end
      end
      entry.matched = matched
      entry.truncated = matched > #list or nil
      entry.param_list = list
      result[#result + 1] = entry
    end
  end
  if #result == 0 then error("no FX matched on the target tracks") end
  return { fx = result }
end

-- Display text -> number. Handles "-18.0 dB", "4.0:1", "8.00 kHz" / "8k", "-inf".
local function parse_display(text)
  text = tostring(text or "")
  if lower(text):find("-inf", 1, true) then return -math.huge end
  local num, rest = text:match("([-+]?%d*%.?%d+)%s*(.*)$")
  if not num then return nil end
  local value = tonumber(num)
  if value and rest:match("^[kK]") then value = value * 1000 end
  return value
end

local function formatter(track, fx, p)
  local original = reaper.TrackFX_GetParamNormalized(track, fx, p)
  local native = reaper.TrackFX_FormatParamValueNormalized
  local ok_native = false
  if native then
    local ok, text = native(track, fx, p, original, "")
    local _, current = reaper.TrackFX_GetFormattedParamValue(track, fx, p, "")
    ok_native = ok and text ~= "" and text == current
  end
  return function(norm)
    if ok_native then
      local _, text = native(track, fx, p, norm, "")
      return text
    end
    reaper.TrackFX_SetParamNormalized(track, fx, p, norm)
    local _, text = reaper.TrackFX_GetFormattedParamValue(track, fx, p, "")
    return text
  end, original
end

local function solve_numeric(format, target)
  local samples = 200
  local best, best_err, best_i = nil, math.huge, 0
  local values = {}
  for i = 0, samples do
    local v = parse_display(format(i / samples))
    values[i] = v
    if v then
      local err = math.abs(v - target)
      if err < best_err then best, best_err, best_i = i / samples, err, i end
    end
  end
  if not best then return nil end
  -- Refine on each side of the best sample, assuming local monotonicity.
  for _, side in ipairs({ -1, 1 }) do
    local j = best_i + side
    local va, vb = values[best_i], values[j]
    if vb and va and ((va - target) * (vb - target) <= 0) and va ~= vb then
      local lo, hi = best_i / samples, j / samples
      local flo = va
      for _ = 1, 40 do
        local mid = (lo + hi) / 2
        local vm = parse_display(format(mid))
        if not vm then break end
        if (vm - target) * (flo - target) <= 0 then hi = mid else lo, flo = mid, vm end
      end
      local candidate = (lo + hi) / 2
      local vc = parse_display(format(candidate))
      if vc and math.abs(vc - target) <= best_err then best, best_err = candidate, math.abs(vc - target) end
    end
  end
  local lo_v, hi_v = math.huge, -math.huge
  for i = 0, samples do
    local v = values[i]
    if v and v > -math.huge then lo_v, hi_v = math.min(lo_v, v), math.max(hi_v, v) end
  end
  return best, best_err, lo_v, hi_v
end

local function clean(text)
  return (lower(text):gsub("^%s+", ""):gsub("%s+$", ""))
end

-- Stepped/enum params show one label over a range of positions: return the centre of the first
-- run that shows the wanted text exactly (or, failing that, starts with it).
local function solve_text(format, target)
  local wanted = clean(target)
  local steps = 400
  local function run_centre(match)
    local first, last = nil, nil
    for i = 0, steps do
      if match(clean(format(i / steps))) then
        first = first or i
        last = i
      elseif first then
        break
      end
    end
    if first then return (first + last) / 2 / steps end
    return nil
  end
  return run_centre(function(text) return text == wanted end)
    or run_centre(function(text) return text:sub(1, #wanted) == wanted end)
end

-- True when the param already shows the requested value, so fx-set leaves it untouched.
local function already_at(current, target)
  if clean(current) == clean(target) then return true end
  local a, b = parse_display(current), parse_display(target)
  if a and b and a > -math.huge and b > -math.huge then
    local digits = tostring(current):match("%d+%.(%d+)")
    local tolerance = digits and (0.5 * 10 ^ -#digits) or 0.5
    return math.abs(a - b) <= tolerance + 1e-9
  end
  return false
end

local function command_set_fx_param(command)
  local changed = {}
  local tracks = fx_tracks(command.filter)
  if #tracks == 0 then error("no tracks matched") end
  for _, track in ipairs(tracks) do
    local fxs = matching_fx(track, command)
    if #fxs == 0 then
      error("no FX matched on " .. track_label(track))
    elseif #fxs > 1 then
      local names = {}
      for _, fx in ipairs(fxs) do
        local shown = fx_names(track, fx)
        names[#names + 1] = (fx + 1) .. ": " .. shown
      end
      error("several FX match on " .. track_label(track) .. " (" .. table.concat(names, "; ") .. "); use --slot")
    end
    local fx = fxs[1]
    local p
    if command.paramIndex then
      p = math.floor(tonumber(command.paramIndex)) - 1
      if p < 0 or p >= reaper.TrackFX_GetNumParams(track, fx) then error("param index out of range") end
    else
      local found = find_params(track, fx, command.param)
      if #found == 0 then error("param not found: " .. tostring(command.param)) end
      if #found > 1 then
        local names = {}
        for i = 1, math.min(#found, 12) do
          local _, name = reaper.TrackFX_GetParamName(track, fx, found[i], "")
          names[#names + 1] = (found[i] + 1) .. ": " .. name
        end
        error("several params match \"" .. tostring(command.param) .. "\" (" .. table.concat(names, "; ") .. "); use --param-index or the exact name")
      end
      p = found[1]
    end

    local before = param_info(track, fx, p)
    local norm
    if command.normalized ~= nil then
      norm = math.max(0, math.min(1, tonumber(command.normalized)))
    elseif already_at(before.value, command.value) then
      norm = reaper.TrackFX_GetParamNormalized(track, fx, p)
    else
      local format, original = formatter(track, fx, p)
      local target = command.value
      local numeric = parse_display(target)
      local ok, solved, err, lo_v, hi_v = pcall(function()
        if numeric then return solve_numeric(format, numeric) end
        return solve_text(format, target)
      end)
      if not ok or not solved then
        reaper.TrackFX_SetParamNormalized(track, fx, p, original)
        error("could not reach value \"" .. tostring(target) .. "\" for " .. before.name .. (ok and "" or (": " .. tostring(solved))))
      end
      if numeric and err and lo_v and hi_v then
        local span = math.max(1e-9, hi_v - lo_v)
        if err > span * 0.02 + 1e-6 then
          reaper.TrackFX_SetParamNormalized(track, fx, p, original)
          error(string.format("value %s out of reach for %s (range %s .. %s)", tostring(target), before.name, tostring(lo_v), tostring(hi_v)))
        end
      end
      norm = solved
    end
    reaper.TrackFX_SetParamNormalized(track, fx, p, norm)
    local after = param_info(track, fx, p)
    local shown = fx_names(track, fx)
    changed[#changed + 1] = {
      track = track_label(track),
      fx = shown,
      slot = fx + 1,
      param = after.name,
      before = before.value,
      after = after.value,
      normalized = after.normalized
    }
  end
  return { changed = #changed, params = changed }
end

-- Link an FX parameter to a MIDI CC with REAPER parameter modulation (MIDI link), so a control the plugin exposes
-- only as a host parameter (e.g. Spitfire's Bow Emph.) can be written as a CC lane inside each MIDI take.
-- value = baseline + scale * cc / 127 + offset; cc = false/"off" removes the link.
local function command_link_fx_param_cc(command)
  if not reaper.TrackFX_SetNamedConfigParm then error("this REAPER has no TrackFX_SetNamedConfigParm") end
  local linked = {}
  local tracks = fx_tracks(command.filter)
  if #tracks == 0 then error("no tracks matched") end
  for _, track in ipairs(tracks) do
    local fxs = matching_fx(track, command)
    if #fxs ~= 1 then error((#fxs == 0 and "no FX" or "several FX") .. " matched on " .. track_label(track)) end
    local fx = fxs[1]
    local p
    if command.paramIndex then
      p = math.floor(tonumber(command.paramIndex)) - 1
    else
      local found = find_params(track, fx, command.param)
      if #found ~= 1 then error("param \"" .. tostring(command.param) .. "\" matched " .. #found .. " params") end
      p = found[1]
    end
    if p < 0 or p >= reaper.TrackFX_GetNumParams(track, fx) then error("param index out of range") end
    local key = "param." .. p .. "."
    local function set(k, v) reaper.TrackFX_SetNamedConfigParm(track, fx, key .. k, tostring(v)) end
    local function get(k)
      local ok, v = reaper.TrackFX_GetNamedConfigParm(track, fx, key .. k)
      return ok and v or nil
    end
    local off = command.cc == false or command.cc == "off"
    if off then
      set("plink.active", 0)
      set("mod.active", 0)
    else
      local cc = math.floor(tonumber(command.cc))
      if cc < 0 or cc > 127 then error("cc must be 0..127") end
      set("mod.active", 1)
      set("mod.baseline", tonumber(command.baseline) or 0)
      set("plink.active", 1)
      set("plink.effect", -100)
      set("plink.param", -1)
      set("plink.midi_bus", 0)
      set("plink.midi_chan", tonumber(command.channel) or 0)
      set("plink.midi_msg", 176)
      set("plink.midi_msg2", cc)
      set("plink.scale", tonumber(command.scale) or 1)
      set("plink.offset", tonumber(command.offset) or 0)
    end
    local _, pname = reaper.TrackFX_GetParamName(track, fx, p, "")
    linked[#linked + 1] = {
      track = track_label(track), fx = (fx_names(track, fx)), slot = fx + 1, param = pname, index = p + 1,
      mod_active = get("mod.active"), plink_active = get("plink.active"), effect = get("plink.effect"),
      midi_chan = get("plink.midi_chan"), midi_msg = get("plink.midi_msg"), cc = get("plink.midi_msg2"),
      scale = get("plink.scale"), offset = get("plink.offset"), baseline = get("mod.baseline")
    }
  end
  return { linked = #linked, params = linked }
end

function M.register(registry)
  registry.command("list_track_fx", command_list_fx, { read_only = true })
  registry.command("get_fx_params", command_get_fx_params, { read_only = true })
  registry.command("set_fx_param", command_set_fx_param)
  registry.command("link_fx_param_cc", command_link_fx_param_cc)
end

return M
