import { bars, pads, brassBeds, motor, downbeat, oct } from "../lib.mjs";

export function storm(p) {
  const first = p.harm(89, ["Gm", "Gm", "Eb", "D7", "Gm", "F", "Eb", "D7"]);
  pads(p, first, 52, -6);
  motor(p, first, { per: 2, level: 66, lo: 48, hi: 75, pattern: [0, 1, 2, 1, 0, 2, 1, 2] });
  brassBeds(p, first, 54);
  bars(p, "HN LEG", 89, [
    "D5:1 G5:1 A5:0.5 Bb5:0.5 D6:1",
    "C6:1 Bb5:1 A5:1 G5:1",
    "Eb5:1 G5:1 Bb5:2",
    "F#5:1 A5:1 D6:2",
    "D5:1 G5:1 A5:0.5 Bb5:0.5 D6:1",
    "D6:1 C6:1 A5:1 F5:1",
    "Eb5:1 G5:1 Bb5:1 A5:1",
    "D6:4"
  ].map((s) => oct(s, -1)), { id: "tema-en-tormenta" });
  p.dyn("HN LEG", [[89, 0, 76], [91, 0, 82], [92, 3, 70], [93, 0, 81], [95, 0, 88], [96, 3, 80]]);
  downbeat(p, 89, 43, 88, true);
  p.timpHit(92, 0, 50, 77);
  p.timpRoll(95, 0, 8, 43, [[95, 0, 39], [96, 3, 78], [97, 0, 82]]);

  const wave = p.harm(97, ["Gm", "Cm", "Eb", "D7", "Gm", "F", "Eb", "D7", "Gm", "Cm", "Eb", "D7"]);
  pads(p, wave, 61, -3);
  motor(p, wave, { per: 3, level: 73, lo: 48, hi: 79, pattern: [0, 2, 1, 2, 0, 1] });
  brassBeds(p, wave, 69);
  bars(p, "OB", 97, [
    "Bb4:1 D5:1 G5:2", "G5:1 F5:1 Eb5:2", "G5:1 Bb5:1 Bb5:2", "A5:1 C6:1 F#5:2",
    "D5:1 G5:1 Bb5:2", "A5:1 F5:1 D5:2", "G5:1 Bb5:1 Bb5:2", "A5:4"
  ], { id: "fragmentos-madera" });
  bars(p, "CL", 105, [
    "D5:1 Bb4:1 G4:2", "Eb5:1 C5:1 G4:2", "G4:1 Bb4:1 Eb5:2", "F#4:1 A4:1 D5:2"
  ], { id: "fragmentos-invertidos" });
  p.dyn(["OB", "CL"], [[97, 0, 69], [100, 0, 77], [101, 0, 82], [104, 3, 81], [105, 0, 78], [107, 0, 88], [108, 3, 90]]);
  [97, 101, 105].forEach((bar, i) => downbeat(p, bar, i === 1 ? 48 : 43, 83 + i * 6, i === 2));
  p.timpRoll(107, 0, 8, 50, [[107, 0, 48], [108, 3, 95], [109, 0, 103]]);

  const fall = p.harm(109, ["Gm", "-", "D7", "D7"]);
  p.pad("VLN1", [fall[0]], 2, 70, 91, { center: 82 });
  p.pad("VLN2", [fall[0]], 2, 62, 79, { center: 70 });
  p.pad("VLA", [fall[0]], 3, 55, 72, { center: 62 });
  p.pad("VC", [fall[0]], 2, 43, 60, { center: 50 });
  p.bass("CB", [fall[0]], 31, 48);
  p.pad("TBN", [fall[0]], 3, 43, 65, { center: 53 });
  p.note("TUBA", 109, 0, 4, 31, { acc: 5 });
  p.dyn(["VLN1", "VLN2", "VLA", "VC", "CB", "TBN", "TUBA"], [[109, 0, 105], [109, 3.5, 92]]);
  downbeat(p, 109, 43, 116, true);
  p.ensembleHit(109, 0, "sub", 103, { len: 2 });
  // Bar 110 is deliberately empty: the orchestra disappears before the dominant ember.
  const ember = p.harm(111, ["D7", "D7"]);
  p.pad("VLN1", ember, 2, 74, 91, { center: 82 });
  p.pad("VLA", ember, 2, 57, 69, { center: 63 });
  p.bass("CB", ember, 38, 45);
  p.dyn(["VLN1", "VLA", "CB"], [[111, 0, 24], [112, 3, 68], [113, 0, 72]]);
  p.timpRoll(111, 0, 8, 50, [[111, 0, 10], [112, 3, 66], [113, 0, 72]]);
  p.cymSwell(113, 0, 8, 84, 5, 1.25);
}
