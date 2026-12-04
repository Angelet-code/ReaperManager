import { bars, pads, brassBeds, woodBeds, harp, motor, run, downbeat, oct } from "../lib.mjs";
import { THEME_A_FULL, THEME_B } from "./exposition.mjs";

export function finale(p) {
  const build = p.harm(113, ["G", "C", "Em", "D7", "G/B", "C", "D7", "D7"]);
  harp(p, build, 47, 4);
  motor(p, build, { per: 2, level: 55, pattern: [0, 2, 1, 2] });
  bars(p, "VC SOLO", 113, [
    "D4:1 G4:1 A4:0.5 B4:0.5 D5:1", "C5:1 B4:1 A4:1 G4:1",
    "B4:1 E5:1 F#5:0.5 G5:0.5 B5:1", "A5:3 r:1",
    "D4:1 G4:1 A4:0.5 B4:0.5 D5:1", "E5:1.5 D5:0.5 B4:1 G4:1",
    "F#4:1 A4:1 D5:2", "F#4:1 A4:1 D5:1 F#5:1"
  ].map((s) => oct(s, -1)), { id: "reconstruccion-cello" });
  p.dyn("VC SOLO", [[113, 0, 49], [115, 0, 57], [117, 0, 64], [119, 0, 72], [120, 3, 80]]);
  pads(p, p.harm(115, ["Em", "D7", "G/B", "C", "D7", "D7"]), 49);
  brassBeds(p, p.harm(117, ["G/B", "C", "D7", "D7"]), 57);
  bars(p, "HN LEG", 117, [
    "D4:1 G4:1 A4:0.5 B4:0.5 D5:1", "D5:1.5 C5:0.5 B4:1 G4:1", "A4:1 C5:1 B4:1 A4:1", "D5:4"
  ], { id: "reconstruccion-trompas" });
  p.dyn("HN LEG", [[117, 0, 66], [118, 0, 74], [119, 0, 84], [120, 3, 92]]);
  p.timpRoll(119, 0, 8, 43, [[119, 0, 34], [120, 3, 101], [121, 0, 108]]);
  p.cymSwell(121, 0, 6, 110, 8, 1.25);
  run(p, "FL", 120, 2, [67, 71, 74, 79, 83, 86, 89, 91], 0.25, 88);

  const a = p.harm(121, ["G", "Em", "C", "D7", "G", "G/B", "C", "G", "Em", "C", "Am7", "D7", "G/B", "C", "D7", "G"]);
  pads(p, a, 76, 4);
  woodBeds(p, a, 57);
  brassBeds(p, a, 78);
  harp(p, a, 61, 4);
  motor(p, a, { per: 4, level: 74, lo: 55, hi: 83, pattern: [0, 2, 1, 2] });
  bars(p, "VLN1 LEG", 121, THEME_A_FULL, { id: "A-climax-violines" });
  bars(p, "HN LEG", 121, THEME_A_FULL.map((s) => oct(s.replace("E6", "D6"), -1)), { id: "A-climax-trompas" });
  bars(p, "FL", 129, THEME_A_FULL.slice(8, 16), { id: "A-climax-flautas" });
  p.dyn("VLN1 LEG", [[121, 0, 90], [124, 0, 96], [128, 3, 83], [129, 0, 94], [132, 0, 106], [133, 2, 100], [136, 3, 83]]);
  p.dyn("HN LEG", [[121, 0, 86], [124, 0, 91], [128, 3, 75], [129, 0, 90], [132, 0, 101], [133, 2, 92], [136, 3, 74]]);
  p.dyn("FL", [[129, 0, 81], [132, 0, 94], [133, 2, 87], [136, 3, 70]]);
  p.dyn(["HN", "TBN", "TUBA"], [[121, 0, 66], [128, 0, 72], [132, 0, 82], [136, 3, 70]]);
  downbeat(p, 121, 43, 102, true);
  p.timpHit(129, 0, 43, 91);
  p.timpHit(132, 0, 50, 102);
  downbeat(p, 136, 43, 96, false);

  const home = p.harm(137, ["Cmaj7", "G/B", "Am7", "D7", "Em", "Cmaj7", "D7", "G"]);
  pads(p, home, 66, 1);
  harp(p, home, 55, 2);
  bars(p, "OB", 137, THEME_B.slice(0, 4), { id: "B-hogar-oboe" });
  bars(p, "VC SOLO", 141, THEME_B.slice(4, 8).map((s) => oct(s, -1)), { id: "B-hogar-cello" });
  p.dyn(["OB", "VC SOLO"], [[137, 0, 72], [139, 0, 78], [140, 3, 64], [141, 0, 73], [142, 0, 81], [144, 3, 61]]);
  bars(p, "HN LEG", 141, ["B4:4", "A4:4", "A4:4", "G4:4"], { id: "hogar-trompas" });
  p.dyn("HN LEG", [[141, 0, 57], [143, 0, 64], [144, 3, 50]]);

  const last = p.harm(145, ["G/B", "C", "D7", "G", "G", "C", "D7", "G"]);
  pads(p, last, 83, 5);
  woodBeds(p, last, 61);
  brassBeds(p, last, 83);
  motor(p, last, { per: 4, level: 79, lo: 55, hi: 86, pattern: [0, 2, 1, 2] });
  bars(p, "VLN1 LEG", 145, [
    "B5:1.5 A5:0.5 G5:1 E5:1", "A5:1 G5:1 E5:2", "F#5:1 E5:1 D5:1 E5:1", "G5:3.5 r:0.5",
    "D5:0.5 G5:0.5 A5:0.5 B5:0.5 D6:2", "C6:2 B5:1 A5:1", "B5:1 A5:1 D6:2", "G6:3.5 r:0.5"
  ], { id: "ultima-reexposicion" });
  bars(p, "FL", 149, [
    "D5:0.5 G5:0.5 A5:0.5 B5:0.5 D6:2", "C6:2 B5:1 A5:1", "B5:1 A5:1 D6:2", "G6:3.5 r:0.5"
  ], { id: "ultima-reexposicion-flautas" });
  bars(p, "HN LEG", 145, [
    "G4:4", "E4:4", "F#4:4", "G4:3.5 r:0.5", "D4:1 G4:1 A4:1 B4:1", "D5:2 C5:1 B4:1", "D4:1 F#4:1 A4:2", "G4:3.5 r:0.5"
  ], { id: "ultima-reexposicion-trompas" });
  p.dyn(["VLN1 LEG", "FL"], [[145, 0, 88], [148, 0, 91], [149, 0, 103], [150, 0, 111], [151, 2, 115], [152, 3.5, 94]]);
  p.dyn("HN LEG", [[145, 0, 80], [149, 0, 95], [151, 0, 103], [152, 3.5, 83]]);
  const trumpetA = p.harm(129, ["Em", "C", "Am7", "D7", "G/B", "C", "D7", "G"]);
  const trumpetFinal = p.harm(145, ["G/B", "C", "D7", "G", "G", "C", "D7", "G"]);
  p.pad("TPT", trumpetA, 2, 58, 79, { center: 69, bassCovers: true });
  p.pad("TPT", trumpetFinal, 2, 58, 79, { center: 70, bassCovers: true });
  p.dyn("TPT", [[129, 0, 67], [132, 0, 76], [136, 3, 60], [145, 0, 76], [149, 0, 91], [151, 2, 99], [152, 3.5, 78]]);
  downbeat(p, 149, 43, 108, true);
  p.timpRoll(151, 0, 4, 50, [[151, 0, 72], [151, 3, 108], [152, 0, 112]]);
  downbeat(p, 152, 43, 118, true);
  p.ensembleHit(152, 0, "sub", 104, { len: 2 });
}
