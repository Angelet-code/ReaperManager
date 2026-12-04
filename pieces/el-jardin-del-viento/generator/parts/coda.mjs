import { bars, pads, woodBeds, harp, sparkle } from "../lib.mjs";
import { THEME_A, THEME_B } from "./exposition.mjs";

export function coda(p) {
  const memory = p.harm(153, ["G", "Em", "Cmaj7", "D7", "G", "Em", "Cmaj7", "D7"]);
  pads(p, memory, 35, -4);
  harp(p, memory, 38, 2);
  bars(p, "VC SOLO", 153, THEME_B.slice(0, 4).map((s) => s.replace(/([A-G](?:#|b)?)5/g, "$14")), { id: "memoria-cello" });
  bars(p, "OB", 157, THEME_B.slice(4, 8), { id: "memoria-oboe" });
  p.dyn("VC SOLO", [[153, 0, 43], [155, 0, 49], [156, 3, 35]]);
  p.dyn("OB", [[157, 0, 43], [158, 0, 50], [160, 3, 32]]);

  const a = p.harm(161, ["G", "Cmaj7", "G/B", "D7", "Em", "Cmaj7", "D7", "Gadd9"]);
  pads(p, a, 38);
  woodBeds(p, a, 30);
  harp(p, a, 41, 2);
  bars(p, "FL", 161, THEME_A, { id: "despedida-tema" });
  p.dyn("FL", [[161, 0, 46], [163, 0, 52], [164, 3, 38], [165, 0, 49], [166, 0, 55], [168, 3, 32]]);
  bars(p, "HN LEG", 161, ["B4:4", "G4:4", "G4:4", "F#4:4", "E4:4", "E4:4", "D4:4", "G4:4"], { id: "despedida-trompa" });
  p.dyn("HN LEG", [[161, 0, 32], [165, 0, 38], [168, 3, 25]]);

  const light = p.harm(169, ["Gadd9", "Cmaj7", "Dsus4", "Gadd9", "Emadd9", "Cmaj7", "D7", "Gadd9"]);
  pads(p, light.slice(0, 4), 42, 1);
  pads(p, light.slice(4), 28, -5);
  woodBeds(p, light.slice(0, 4), 32);
  harp(p, light, 36, 2);
  sparkle(p, light, 29);
  bars(p, "VLN1 LEG", 169, ["G5:4", "E5:4", "D5:4", "G5:4"], { id: "ultima-luz" });
  p.dyn("VLN1 LEG", [[169, 0, 47], [170, 0, 50], [171, 0, 42], [172, 3, 28]]);
  bars(p, "VC SOLO", 173, ["B4:4", "A4:4", "D4:4", "G4:4"], { id: "jardin-respira" });
  p.dyn("VC SOLO", [[173, 0, 31], [174, 0, 34], [175, 0, 27], [176, 3, 20]]);
  p.dyn(["VLN1", "VLN2", "VLA", "VC", "CB"], [[173, 0, 30], [175, 0, 25], [176, 3.5, 18]]);
}
