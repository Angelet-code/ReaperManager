import { findPatch, loadProfiles } from "file:///A:/PROYECTOS/OPENCODE/Reaper%20Manager/src/music/index.js";

export const TRACKS = {
  "FL": { profile: "spitfire-sso/flutes" },
  "OB": { profile: "spitfire-sso/oboes" },
  "CL": { profile: "spitfire-sso/clarinets" },
  "BSN": { profile: "spitfire-sso/bassoons" },
  "HN LEG": { profile: "spitfire-sso/horns-legato" },
  "HN": { profile: "spitfire-sso/horns" },
  "TPT": { profile: "spitfire-sso/trumpets" },
  "TBN": { profile: "spitfire-sso/trombones" },
  "TUBA": { profile: "spitfire-sso/tuba" },
  "TPT SHORT": { profile: "albion-one/trumpets-xl-short" },
  "TIMP": { profile: "symphony-series/timpani", overrides: { range: { practical: [48, 72], full: [48, 72] } } },
  "CYMBALS": { profile: "symphony-series/cymbal-1" },
  "PERC": { profile: "albion-one/darwin-percussion" },
  "PIANO": { profile: "arturia/piano-v3" },
  "HARP": { patch: "SSO - Harp - Normale", style: "sampled-short", instrument: "harp", family: "harp", overrides: { range: { practical: [47, 91], full: [47, 96] }, humanize: { ms: 5 } } },
  "CELESTA": { patch: "SSO - Celeste", style: "sampled-short", instrument: "piano", family: "keyboards", overrides: { range: { practical: [60, 103], full: [48, 108] }, humanize: { ms: 3 }, velocity: { offset: -8, jitter: 3, keepJitter: 2, minLenQn: 0.06 } } },
  "VLN1 LEG": { profile: "spitfire-sso/violins-1-legato" },
  "VC SOLO": { profile: "spitfire-sso/solo-cello-legato" },
  "VLN1": { profile: "spitfire-sso/violins-1" },
  "VLN2": { profile: "spitfire-sso/violins-2" },
  "VLA": { profile: "spitfire-sso/violas" },
  "VC": { profile: "spitfire-sso/celli" },
  "CB": { profile: "spitfire-sso/basses" },
  "STR SPICC": { profile: "albion-one/strings-short-spiccato" },
  "STR PIZZ": { profile: "albion-one/strings-short-pizzicato" }
};

export const BREATH_GROUPS = {
  principal: ["VLN1 LEG", "FL", "HN LEG"],
  maderas: ["OB", "CL"]
};

const registry = loadProfiles();
function fxOf(name) {
  const decl = TRACKS[name];
  const found = findPatch(registry, decl);
  const match = found?.patch.match?.[0] || decl.patch;
  if (!match) return { name: "ReaSynth" };
  return match.startsWith("VST") || match.startsWith("JS") ? { name: match } : { patch: match };
}
const sendLong = [{ dest: "REV PANORAMIC", db: -14 }];
const sendShort = [{ dest: "REV IMPACT", db: -16 }];
const T = (name, extra = {}) => ({ name, color: extra.color || "#aaaaaa", volume_db: 0, pan: 0, sends: extra.sends || sendLong, fx: extra.fx || [fxOf(name)], ...extra });
const folder = (name, color) => ({ name, color, folder: 1, volume_db: 0, pan: 0, sends: [] });
const last = { folder: -1 };

export const BUILD_TRACKS = [
  folder("MADERAS", "#6fb36f"),
  T("FL", { color: "#6fb36f" }),
  T("OB", { color: "#6fb36f" }),
  T("CL", { color: "#6fb36f" }),
  T("BSN", { color: "#6fb36f", ...last }),
  folder("METALES", "#d9a23a"),
  T("HN LEG", { color: "#e0b44f" }),
  T("HN", { color: "#d9a23a" }),
  T("TPT", { color: "#d9a23a" }),
  T("TBN", { color: "#d9a23a" }),
  T("TUBA", { color: "#d9a23a", ...last }),
  folder("PERCUSION", "#8a8a8a"),
  T("TIMP", { color: "#8a8a8a", sends: sendShort }),
  T("CYMBALS", { color: "#8a8a8a", sends: sendShort }),
  T("PERC", { color: "#8a8a8a", sends: sendShort, ...last }),
  folder("COLOR", "#8f8fd0"),
  T("HARP", { color: "#c58fe0" }),
  T("CELESTA", { color: "#c58fe0", ...last }),
  folder("CUERDAS", "#c85a5a"),
  T("VLN1 LEG", { color: "#e07171" }),
  T("VC SOLO", { color: "#e07171" }),
  T("VLN1", { color: "#c85a5a" }),
  T("VLN2", { color: "#c85a5a" }),
  T("VLA", { color: "#c85a5a" }),
  T("VC", { color: "#c85a5a" }),
  T("CB", { color: "#9c3f3f" }),
  T("STR SPICC", { color: "#c85a5a", sends: sendShort }),
  T("STR PIZZ", { color: "#c85a5a", sends: sendShort, ...last }),
  { name: "REV PANORAMIC", color: "#5a5a8a", volume_db: -4, pan: 0, sends: [], fx: [{ candidates: ["VST3:RVerb Stereo (Waves)", "ReaVerbate"] }] },
  { name: "REV IMPACT", color: "#5a5a8a", volume_db: -6, pan: 0, sends: [], fx: [{ candidates: ["VST3:RVerb Stereo (Waves)", "ReaVerbate"] }] }
];
