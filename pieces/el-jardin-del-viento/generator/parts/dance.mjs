import { bars, pads, harp, pizz, motor, woodBeds, downbeat, oct } from "../lib.mjs";

const DANCE_1 = [
  "A4:1 D5:1 E5:0.5 F#5:0.5",
  "E5:1 D5:1 B4:1",
  "A4:1 B4:1 D5:1",
  "E5:3",
  "A4:1 D5:1 E5:0.5 F#5:0.5",
  "A5:1.5 F#5:0.5 E5:1",
  "B4:1 D5:1 E5:1",
  "D5:3"
];
const DANCE_2 = [
  "B4:1 D5:1 G5:1",
  "F#5:1 E5:1 D5:1",
  "C#5:1.5 B4:0.5 A4:1",
  "B4:3",
  "A4:1.5 F#4:0.5 D4:1",
  "E4:1 F#4:1 G4:1",
  "A4:1 B4:1 C#5:1",
  "D5:3"
];
const CHORDS = ["D", "A/C#", "Bm", "A7", "D", "D/F#", "G", "D", "G", "D/F#", "Em", "A7", "Bm", "G", "A7", "D"];

export function dance(p) {
  const rows1 = p.harm(57, CHORDS);
  pizz(p, rows1, 56);
  harp(p, rows1, 47, 3);
  motor(p, rows1, { per: 2, level: 47, lo: 55, hi: 81, pattern: [0, 2, 1, 2] });
  bars(p, "CL", 57, DANCE_1, { id: "danza-clarinete" });
  bars(p, "OB", 65, DANCE_2, { id: "danza-oboe" });
  p.dyn("CL", [[57, 0, 60], [60, 0, 55], [61, 0, 63], [63, 0, 67], [64, 2.5, 47]]);
  p.dyn("OB", [[65, 0, 63], [66, 0, 69], [68, 2.5, 52], [69, 0, 61], [71, 0, 68], [72, 2.5, 48]]);
  pads(p, p.harm(65, CHORDS.slice(8)), 39);
  downbeat(p, 57, 50, 52, false);
  p.timpHit(64, 0, 50, 51);
  p.timpHit(72, 0, 50, 58);

  const rows2 = p.harm(73, [...CHORDS.slice(0, 12), "Bm", "G", "D7", "D7"]);
  pads(p, rows2, 48, 2);
  woodBeds(p, rows2, 40);
  harp(p, rows2, 52, 3);
  pizz(p, rows2, 61);
  bars(p, "FL", 73, DANCE_1.map((s) => oct(s, 1)), { id: "danza-flautas" });
  bars(p, "VLN1 LEG", 81, DANCE_2.map((s) => oct(s, 1)), { id: "danza-violines" });
  p.dyn("FL", [[73, 0, 61], [76, 0, 65], [77, 0, 69], [79, 0, 74], [80, 2.5, 53]]);
  p.dyn("VLN1 LEG", [[81, 0, 69], [82, 0, 75], [84, 2.5, 58], [85, 0, 72], [87, 0, 78], [88, 2.5, 55]]);
  bars(p, "HN LEG", 81, [
    "D5:3", "D5:3", "B4:3", "C#5:3", "B4:3", "G4:3", "A4:3", "A4:3"
  ], { id: "danza-trompas" });
  p.dyn("HN LEG", [[81, 0, 52], [84, 0, 58], [87, 0, 68], [88, 2.5, 56]]);
  downbeat(p, 81, 50, 66, false);
  p.timpRoll(87, 0, 6, 50, [[87, 0, 35], [88, 2, 65], [89, 0, 72]]);
  p.cymSwell(89, 0, 5, 82, 10, 1.25);
}
