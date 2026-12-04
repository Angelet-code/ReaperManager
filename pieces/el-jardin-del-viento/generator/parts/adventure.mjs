import { bars, pads, brassBeds, woodBeds, harp, motor, run, downbeat, oct } from "../lib.mjs";
import { THEME_A_FULL, THEME_B } from "./exposition.mjs";

export function adventure(p) {
  const a = p.harm(25, ["G", "Em", "C", "D7", "G", "G/B", "C", "G", "Em", "C", "Am7", "D7", "G/B", "C", "D7", "G"]);
  pads(p, a, 54);
  woodBeds(p, a, 39);
  harp(p, a, 48, 4);
  motor(p, a, { per: 2, level: 51, lo: 50, hi: 76, pattern: [0, 2, 1, 2] });
  bars(p, "HN LEG", 25, THEME_A_FULL.slice(0, 8).map((s) => oct(s.replace("E6", "D6"), -1)), { id: "A-trompas" });
  p.dyn("HN LEG", [[25, 0, 70], [27, 0, 76], [28, 3, 57], [29, 0, 73], [30, 0, 84], [31, 2, 74], [32, 3, 53]]);
  bars(p, "VLN1 LEG", 33, THEME_A_FULL.slice(8, 16), { id: "A-violines" });
  bars(p, "FL", 33, THEME_A_FULL.slice(8, 12), { id: "A-viento-octava" });
  p.dyn("VLN1 LEG", [[33, 0, 74], [35, 0, 82], [36, 3, 65], [37, 0, 79], [38, 0, 90], [39, 2, 76], [40, 3, 57]]);
  p.dyn("FL", [[33, 0, 63], [35, 0, 71], [36, 3, 54]]);
  brassBeds(p, p.harm(33, ["Em", "C", "Am7", "D7", "G/B", "C", "D7", "G"]), 56);
  downbeat(p, 25, 43, 67, false);
  p.timpHit(36, 2, 50, 65);
  downbeat(p, 40, 43, 76, false);

  const b = p.harm(41, ["Em", "Em/D", "Cmaj7", "D7", "Em", "Cmaj7", "Am7", "G"]);
  pads(p, b, 43, -2);
  harp(p, b, 42, 2);
  bars(p, "OB", 41, THEME_B.slice(0, 4), { id: "B-oboe" });
  bars(p, "CL", 45, THEME_B.slice(4, 8), { id: "B-clarinete" });
  p.dyn(["OB", "CL"], [[41, 0, 52], [43, 0, 58], [44, 3, 43], [45, 0, 55], [46, 0, 61], [48, 3, 40]]);
  lineCounter(p);

  const tr = p.harm(49, ["Em", "C", "G", "D7", "Em", "C", "A7", "A7"]);
  pads(p, tr, 52, 3);
  motor(p, tr, { per: 3, level: 62, pattern: [0, 1, 2, 1] });
  brassBeds(p, tr, 62);
  bars(p, "HN LEG", 49, [
    "B4:1 E5:1 F#5:0.5 G5:0.5 B5:1",
    "A5:1 G5:1 E5:2",
    "D5:1 G5:1 A5:0.5 B5:0.5 D6:1",
    "A5:3 r:1",
    "B4:1 E5:1 F#5:0.5 G5:0.5 B5:1",
    "C6:2 A5:1 G5:1",
    "C#5:1 E5:1 A5:2",
    "C#5:1 E5:1 A5:1 C#6:1"
  ].map((s) => oct(s, -1)), { id: "desarrollo-cabeza" });
  p.dyn("HN LEG", [[49, 0, 68], [51, 0, 75], [53, 0, 79], [55, 0, 88], [56, 3, 91]]);
  p.dyn(["VLN1", "VLN2", "VLA", "VC", "CB"], [[49, 0, 52], [52, 0, 64], [54, 0, 72], [56, 3, 82]]);
  p.cymSwell(57, 0, 4, 86, 12, 1.25);
  p.timpRoll(56, 0, 4, 45, [[56, 0, 25], [56, 3, 76], [57, 0, 82]]);
  run(p, "FL", 56, 2, [69, 74, 78, 81, 85, 86, 90, 93], 0.25, 79);
}

function lineCounter(p) {
  bars(p, "VC SOLO", 41, [
    "B4:4", "B4:4", "G4:4", "A4:4", "B4:4", "E5:4", "D5:4", "B4:4"
  ], { id: "B-contracanto" });
  p.dyn("VC SOLO", [[41, 0, 38], [44, 0, 45], [46, 0, 49], [48, 3, 34]]);
}
