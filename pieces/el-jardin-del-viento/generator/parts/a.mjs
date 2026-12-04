// Section A of "generator". Write notes, lines and dynamic curves with the piece's helpers
// (p.line, p.mel, p.note, p.chord, p.harm, p.pad, p.bass, p.harpArp, p.dyn, p.timpRoll, ...).
export function sectionA(p) {
  // replace with the real material; keep notes and dynamics here, the engine plays them
  const rows = p.harm(1, ["Dm", "Gm/D", "A7/C#", "Dm"]);
  p.line("FL SOLO", 1, 0, p.mel("D5:2 E5:1 F5:1 | A5:3 G5:1 | E5:2 C#5:2 | D5:4"));
  p.dyn("FL SOLO", [[1, 0, 50], [3, 0, 66], [4, 2, 40]]);
  p.pad("STR LONG", rows, 3, 52, 67, { center: 59 });
  p.bass("LO STR LONG", rows, 38, 52);
  p.dyn(["STR LONG", "LO STR LONG"], [[1, 0, 40], [3, 0, 55], [5, 0, 35]]);
  p.timpRoll(4, 0, 4, 38, [[4, 0, 20], [4, 3, 90]]);
  p.timpHit(5, 0, 38, 100);
}
