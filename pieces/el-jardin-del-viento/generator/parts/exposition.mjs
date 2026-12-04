import { bars, line, pads, woodBeds, harp, sparkle } from "../lib.mjs";

export const THEME_A = [
  "D5:1 G5:1 A5:0.5 B5:0.5 D6:1",
  "C6:1 B5:1 A5:1 G5:1",
  "E5:1 G5:1 A5:1 B5:1",
  "A5:3 r:1",
  "D5:1 G5:1 A5:0.5 B5:0.5 D6:1",
  "E6:1.5 D6:0.5 B5:1 G5:1",
  "E5:1 G5:1 A5:1 B5:1",
  "G5:3.5 r:0.5"
];

export const THEME_A_FULL = [
  ...THEME_A.slice(0, 4),
  ...THEME_A.slice(4, 8),
  "B5:1 D6:1 C6:1 B5:0.5 A5:0.5",
  "G5:2 E5:1 G5:1",
  "A5:1 C6:1 B5:1 A5:1",
  "D6:3.5 r:0.5",
  "B5:1.5 A5:0.5 G5:1 E5:1",
  "A5:1 G5:1 E5:2",
  "F#5:1 E5:1 D5:1 E5:1",
  "G5:3.5 r:0.5"
];

export const THEME_B = [
  "E5:2 G5:1 F#5:1",
  "E5:1 D5:1 B4:2",
  "C5:2 E5:1 G5:1",
  "F#5:2.5 D5:1 r:0.5",
  "E5:2 G5:1 B5:1",
  "A5:1 G5:1 F#5:2",
  "E5:1 F#5:1 G5:1 A5:1",
  "G5:3.5 r:0.5"
];

export function exposition(p) {
  const intro = p.harm(1, ["Gadd9", "Emadd9", "Cmaj7", "Dsus4", "G/B", "Cmaj7", "D7", "Gadd9"]);
  pads(p, intro, 30, -5);
  harp(p, intro, 35, 2);
  sparkle(p, intro.filter((_, i) => i % 2 === 0), 29);
  bars(p, "FL", 5, [
    "r:2 D5:0.5 G5:0.5 A5:0.5 B5:0.5",
    "D6:2 B5:1 A5:1",
    "E5:1 G5:1 A5:1 B5:1",
    "G5:3 r:1"
  ], { id: "umbral" });
  p.dyn("FL", [[5, 0, 38], [6, 0, 47], [7, 2, 43], [8, 3, 30]]);

  const a1 = p.harm(9, ["G", "Em", "C", "D7", "G", "G/B", "C", "G"]);
  pads(p, a1, 38);
  harp(p, a1, 43, 2);
  woodBeds(p, a1, 31);
  bars(p, "FL", 9, THEME_A, { id: "A-exposicion" });
  p.dyn("FL", [[9, 0, 52], [11, 0, 58], [12, 3, 43], [13, 0, 55], [14, 0, 66], [15, 2, 58], [16, 3, 40]]);
  sparkle(p, a1.filter((_, i) => [0, 3, 4, 7].includes(i)), 32);

  const a2 = p.harm(17, ["Em", "C", "Am7", "D7", "G/B", "C", "D7", "G"]);
  pads(p, a2, 43, 2);
  harp(p, a2, 46, 3);
  bars(p, "OB", 17, THEME_A_FULL.slice(8, 12), { id: "A-oboe" });
  bars(p, "VC SOLO", 21, THEME_A_FULL.slice(12, 16).map((s) => s.replace(/([A-G](?:#|b)?)5/g, "$14").replace(/([A-G](?:#|b)?)6/g, "$15")), { id: "A-cello" });
  p.dyn("OB", [[17, 0, 54], [19, 0, 63], [20, 2, 66], [20, 3.75, 48]]);
  p.dyn("VC SOLO", [[21, 0, 50], [22, 0, 55], [23, 2, 48], [24, 3.5, 35]]);
  line(p, "HN LEG", 21, "G4:4 B4:4 A4:4 G4:4", { beats: 16, id: "cuerno-recuerdo" });
  p.dyn("HN LEG", [[21, 0, 37], [23, 0, 43], [24, 3, 30]]);
}
