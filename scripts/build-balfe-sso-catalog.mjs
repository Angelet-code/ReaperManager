// Builds reference-midi/balfe-sso.json: SSO tracks of the Lorne Balfe sessions grouped by section and articulation.
// Usage: node scripts/build-balfe-sso-catalog.mjs reference-midi
import { readFileSync, writeFileSync } from "node:fs";
const root = process.argv[2];
const STR = String.raw`(Symphonic Strings|SYM STR|^SYM String)`;
const BRS = String.raw`(Symphonics? Brass|SYM BRS|SYM TBN|^SF (Bass Trombones|Tuba Solo)|SF Symphonic - g - Bass)`;
const WW = String.raw`(Symphonics? (Woodwinds|Wodwinds|Woodinds|Winds)|Spitifre Symphonic Woodwinds|SYM WW)`;
const SHORT = String.raw`(SPICC|Spiccato|Staccat|STACC|Pizz|Marcato|Shorts|\bSH\b|acct|Bells up)`;
const LEG = String.raw`(Pleg|Performance legato|Legato|\bLeg\b)`;
const both = (a, b) => `(?=.*${a})(?=.*${b})`;
const trackGroups = [
  { match: both(STR, SHORT), group: "sso-str-short" },
  { match: both(STR, LEG), group: "sso-str-legato" },
  { match: STR, group: "sso-str-long" },
  { match: both(BRS, SHORT), group: "sso-brass-short" },
  { match: both(BRS, LEG), group: "sso-brass-legato" },
  { match: BRS, group: "sso-brass-long" },
  { match: both(WW, SHORT), group: "sso-ww-short" },
  { match: both(WW, LEG), group: "sso-ww-legato" },
  { match: WW, group: "sso-ww-long" },
  { match: String.raw`(SF Percussion|Spitfire Percussion|SF PERC)`, group: "sso-perc" },
];
const cat = JSON.parse(readFileSync(`${root}/catalog.json`, "utf8"));
const files = cat.files.filter((f) => f.path.startsWith("_downloads/balfe/")).map((f) => ({
  path: f.path, kind: "perf", group: "sso",
  tracks: String.raw`^(?!.*(\(D\)|Core Tech|Trem|Falls)).*`, // (D) = doubled copy of another track
  trackGroups,
}));
const groups = Object.fromEntries(trackGroups.map((t) => [t.group, { library: "Spitfire Symphony Orchestra family (Lorne Balfe sessions)", cc: { expr: 11, dyn: 1, vib: 21 } }]));
writeFileSync(`${root}/balfe-sso.json`, JSON.stringify({ _note: "Balfe sessions, SSO tracks only, by section and articulation. Study only.", groups, files }, null, 1));
