// Funciones de 03-orquestacion.md §6, expresadas como datos ejecutables.
// Los rangos `when` usan compases locales, inclusivos. No hay alturas escritas aquí: salen de parseChord/voice.
const P = (host, tech, voices, range, center, when = null) => ({ host, tech, voices, range, center, when });
const B = (host, tech = "Long", range = [40, 60], near = 48, rhythm = "long", when = null) => ({ host, tech, range, near, rhythm, when });
const M = (host, tech, rhythm, range, center, pattern = [0, 1, 2, 1], when = null) => ({ host, tech, rhythm, range, center, pattern, when });
const R = (host, tech, bars, range = [55, 74], variant = 0) => ({ host, tech, bars, range, variant });
const S = (id, transition, data) => ({ id, transition, pads: [], bass: [], movement: [], responses: [], ...data });

export const SECTIONS = {
  "I.intro": S("I.intro", "Asus4 interno → Dm; handoff FL→CL en 5", {
    pads: [P("V2 AT", "Long CS", 2, [60, 76], 66), P("VA AT", "Long CS", 1, [50, 67], 57)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 43], 38)], movement: [M("VA AT", "Long CS", "inner", [52, 67], 58, [0], [[5, 8]])]
  }),
  "I.A": S("I.A", "Semicadencia A; relevos FL/CL ya escritos", {
    pads: [P("V2 AT", "Long", 2, [60, 76], 65), P("VA AT", "Long", 1, [50, 67], 57)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 43], 38), B("BSN a2 AT", "Long", [43, 60], 50, "long", [[13, 16]])],
    movement: [M("VA AT", "Long", "inner", [50, 67], 58, [0])]
  }),
  "I.A_prime": S("I.A_prime", "A7–Dm en 23–24; OB→V1 en 21", {
    pads: [P("V2 AT", "Long", 2, [60, 79], 66), P("HN a6 AT", "Long", 1, [48, 65], 55)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 43], 38), B("BSN a2 AT", "Long", [43, 60], 50, "long", [[23, 24]])],
    movement: [M("VA AT", "Long", "inner", [50, 69], 58, [0])], responses: [R("CL a2 AT", "Long", [18, 20], [55, 69], 1)]
  }),
  "I.B": S("I.B", "D7–G; B común G→E; A7 de retorno; SYN solo 33–36", {
    pads: [P("V2 AT", "Long", 2, [60, 79], 66), P("HN a6 AT", "Long", 1, [48, 67], 55, [[29, 36]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 43], 38), B("BSN a2 AT", "Long", [43, 60], 50, "long", [[33, 36]])],
    responses: [R("OB a2 AT", "Long", [30, 34], [62, 76], 0), R("FL a2 AT", "Long", [32, 36], [67, 81], 1), R("HN a6 AT", "Long", [29, 33], [50, 65], 2)]
  }),
  "I.desarrollo": S("I.desarrollo", "Pedal D 37–42; Em–A7; handoff en 44", {
    pads: [P("V2 AT", "Long CS", 2, [58, 74], 64), P("HN a6 AT", "Long", 1, [48, 65], 55, [[43, 44]])],
    bass: [B("CB AT", "Long", [28, 43], 38), B("VC AT", "Long", [40, 55], 48, "long", [[43, 44]])],
    movement: [M("VA AT", "Spiccato", "half", [52, 69], 59, [0, 1, 2, 1]), M("VC AT", "Spiccato", "quarter", [43, 62], 50, [0, 2, 1, 2], [[37, 42]])],
    responses: [R("BSN a2 AT", "Long", [41, 42], [43, 60], 2)]
  }),
  "I.retransition": S("I.retransition", "Tres ataques; A7; último medio pulso sin nuevos ataques", {
    pads: [P("V2 AT", "Long", 1, [60, 76], 65, [[45, 47]]), P("V2 AT", "Marcato Attack", 2, [60, 79], 67, [[48, 48]]), P("HN a6 AT", "Long", 1, [48, 67], 55, [[46, 46], [48, 48]])],
    bass: [B("VC AT", "Long CS", [40, 57], 49), B("CB AT", "Long", [28, 45], 40)],
    movement: [M("VA AT", "Spiccato", "attacks", [52, 69], 59, [0, 1, 2])], responses: [R("HN a6 AT", "Tenuto", [45, 47], [50, 69], 1)]
  }),
  "I.A_double_prime": S("I.A_double_prime", "Clímax 49–54; retirada 55–56; A7 attacca a II", {
    pads: [P("V2 AT", "Long", 2, [60, 79], 67), P("CL a2 AT", "Long", 1, [52, 69], 59), P("HN a6 AT", "Long", 1, [48, 69], 57)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Spiccato", "half", [52, 72], 60, [0, 1, 2, 1], [[49, 54]]), M("VA AT", "Long", "inner", [52, 69], 58, [0], [[55, 56]])],
    responses: [R("FL a2 AT", "Long", [50, 54], [67, 81], 0), R("OB a2 AT", "Long", [52, 56], [62, 76], 1)]
  }),

  "II.intro": S("II.intro", "D mayor tras I; motor sin HN 1–4; HN 5–8", {
    pads: [P("V1 AT", "Long CS", 2, [60, 79], 66)],
    bass: [B("CB AT", "Pizzicato", [28, 45], 38, "half"), B("BSN a2 AT", "Staccato", [40, 60], 48, "quarter")],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 76], 66, [0, 1, 2, 1]), M("VA AT", "Spiccato", "quarter", [50, 69], 58, [0, 2, 1, 2]), M("VC AT", "Spiccato", "quarter", [43, 60], 50, [0, 1, 2, 1])],
    responses: [R("FL a2 AT", "Staccato", [6, 8], [67, 79], 0), R("OB a2 AT", "Staccato", [5, 7], [62, 74], 1)]
  }),
  "II.A": S("II.A", "Semicadencia A7; F natural→E en 19; handoffs por bloques", {
    pads: [P("V1 AT", "Long", 2, [60, 79], 66, [[9, 18], [21, 24]]), P("CL a2 AT", "Long", 1, [52, 69], 58, [[9, 20]]), P("BSN a2 AT", "Long", 1, [43, 60], 50)],
    bass: [B("VC AT"), B("CB AT", "Pizzicato", [28, 45], 38, "half")],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 79], 67, [0, 2, 1, 2]), M("VA AT", "Spiccato", "quarter", [50, 69], 58, [0, 1, 2, 1])]
  }),
  "II.A_prime": S("II.A_prime", "C11–Cadd9–C/G–C; cadencia D en 40", {
    pads: [P("V2 AT", "Long", 2, [60, 79], 66), P("CL a2 AT", "Long", 1, [52, 69], 58), P("BSN a2 AT", "Long", 1, [43, 60], 50)],
    bass: [B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [43, 60], 50, "long", [[37, 40]])],
    movement: [M("VA AT", "Spiccato", "eighth", [50, 72], 59, [0, 1, 2, 1]), M("VC AT", "Spiccato", "quarter", [43, 62], 50, [0, 2, 1, 2])],
    responses: [R("HN a6 AT", "Long", [26, 30, 34, 38], [48, 69], 2)]
  }),
  "II.B": S("II.B", "D7–G; F#7–Bm solo 47–48; C–A7–D; GTR sale tras 48", {
    pads: [P("V2 AT", "Long", 2, [58, 76], 64), P("HN a6 AT", "Long", 1, [48, 65], 55, [[53, 56]])],
    bass: [B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Spiccato", "half", [50, 69], 58, [0, 1, 2, 1], [[41, 48]]), M("V2 AT", "Long", "inner", [58, 76], 64, [0], [[49, 56]])],
    responses: [R("OB a2 AT", "Long", [44, 52], [62, 74], 1)]
  }),
  "II.desarrollo": S("II.desarrollo", "Pedal D; Bb de color; dos ataques 65–68; SYN sale tras 64", {
    pads: [P("HN a6 AT", "Long", 1, [41, 60], 50), P("CL a2 AT", "Long", 1, [52, 69], 58, [[57, 60]]), P("BSN a2 AT", "Long", 1, [40, 60], 48)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38)],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 79], 67, [0, 1, 2, 1]), M("VA AT", "Spiccato", "quarter", [50, 72], 59, [0, 2, 1, 2])]
  }),
  "II.retransition": S("II.retransition", "Pedal A7; tresillo solo V1; última corchea vacía", {
    pads: [P("BSN a2 AT", "Long", 1, [43, 60], 50), P("CL a2 AT", "Long", 1, [53, 69], 59), P("HN a6 AT", "Long", 1, [53, 69], 60)],
    bass: [B("VC AT", "Long", [40, 57], 49), B("CB AT", "Long", [28, 45], 40)],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 79], 67, [0, 2, 1, 2], [[69, 71]]), M("VA AT", "Spiccato", "quarter", [53, 72], 60, [0, 1, 2, 1], [[69, 72]])],
    responses: [R("FL a2 AT", "Long", [69, 71], [69, 81], 0), R("OB a2 AT", "Long", [70, 72], [62, 76], 1)]
  }),
  "II.A_double_prime": S("II.A_double_prime", "TPT/TRB/TBA desde 81; ff 81–84; A7 final engañoso", {
    pads: [P("BSN a2 AT", "Long", 1, [40, 62], 49), P("CL a2 AT", "Long", 1, [52, 72], 60), P("HN a6 AT", "Long", 1, [48, 69], 56), P("TRB a2 AT", "Long", 1, [40, 62], 50, [[81, 88]]), P("TBA AT", "Long", 1, [28, 48], 38, [[81, 88]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 81], 68, [0, 1, 2, 1], [[73, 80]]), M("VA AT", "Spiccato", "quarter", [50, 72], 60, [0, 2, 1, 2], [[73, 80]]), M("V2 AT", "Marcato Attack", "half", [60, 81], 68, [0, 2, 1, 2], [[81, 88]]), M("VA AT", "Marcato Attack", "quarter", [50, 72], 60, [0, 1, 2, 1], [[81, 88]])],
    responses: [R("FL a2 AT", "Long", [74, 78, 82, 86], [67, 83], 0), R("OB a2 AT", "Long", [76, 80, 84, 88], [62, 79], 1), R("CL a2 AT", "Long", [73, 77, 85], [55, 72], 2)]
  }),
  "II.coda_rota": S("II.coda_rota", "Sin motor desde 93; A7b9→Dm de III", {
    pads: [P("V1 AT", "Long CS", 1, [55, 74], 62), P("V2 AT", "Long CS", 2, [55, 72], 62)],
    bass: [B("VC AT", "Long CS", [40, 57], 48), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48, "long", [[89, 94]])],
    movement: [M("V2 AT", "Long CS", "inner", [55, 72], 61, [0], [[89, 92]])]
  }),

  "III.A": S("III.A", "Silencios M3 intactos; A7b9 heredado→Dm; semicadencia", {
    pads: [P("V2 AT", "Long CS", 1, [55, 69], 60), P("VA AT", "Long CS", 1, [48, 64], 55), P("V1 AT", "Long CS", 1, [55, 72], 62, [[5, 8]])],
    bass: [B("CB AT", "Long", [28, 43], 38), B("BSN a2 AT", "Long", [40, 57], 47)],
    movement: [M("VA AT", "Long CS", "inner", [48, 64], 55, [0], [[5, 8]])], responses: [R("BSN a2 AT", "Long", [4, 8], [45, 60], 0)]
  }),
  "III.recuerdo": S("III.recuerdo", "C7–F; C7sus4 interno; GTR→OB/V1", {
    pads: [P("V2 AT", "Long CS", 2, [55, 72], 62), P("VA AT", "Long CS", 1, [48, 67], 56)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48, "long", [[12, 13]])],
    movement: [M("VA AT", "Long CS", "inner", [48, 67], 56, [0])]
  }),
  "III.A_prime": S("III.A_prime", "M1 invertido solo V1 en 23; engaño A7–Bb", {
    pads: [P("V2 AT", "Long CS", 2, [55, 72], 62), P("HN a6 AT", "Long", 1, [48, 65], 55, [[17, 20]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48, "long", [[23, 24]])]
  }),
  "III.desarrollo": S("III.desarrollo", "D7–Gm; maj7 explícitas; aire CL 34; A7b9", {
    pads: [P("V2 AT", "Long CS", 2, [55, 72], 62), P("HN a6 AT", "Long", 1, [41, 60], 50, [[25, 27], [29, 31], [33, 35]])],
    bass: [B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Long CS", "inner", [55, 72], 61, [0])], responses: [R("BSN a2 AT", "Long", [28, 32, 36], [43, 62], 2)]
  }),
  "III.crisis": S("III.crisis", "Tremolo→Marcato; TIMP 45–47; 48 sin nuevos eventos", {
    pads: [P("V2 AT", "Tremolo", 2, [55, 74], 62, [[37, 44]]), P("VA AT", "Tremolo", 1, [50, 69], 58, [[37, 44]]), P("BSN a2 AT", "Long", 1, [40, 60], 48, [[37, 47]]), P("V2 AT", "Marcato Attack", 2, [55, 76], 63, [[45, 47]]), P("VA AT", "Marcato Attack", 1, [50, 69], 58, [[45, 47]])],
    bass: [B("VC AT", "Long", [40, 60], 48, "long", [[37, 47]]), B("CB AT", "Long", [28, 45], 38, "long", [[37, 47]]), B("BSN a2 AT", "Long", [40, 60], 48, "long", [[37, 47]])],
    responses: [R("OB a2 AT", "Long", [38, 42, 46], [62, 76], 0), R("CL a2 AT", "Long", [40, 44], [55, 72], 1)]
  }),
  "III.ausencia": S("III.ausencia", "D/A sin F en acompañamiento 49–52; filtro SYN se cierra; VA continúa", {
    pads: [P("V2 AT", "Long CS", 1, [55, 69], 60)],
    bass: [B("VC AT", "Long", [40, 60], 48, "long", [[53, 56]]), B("CB AT", "Long", [28, 45], 38)],
    responses: [R("HN a6 AT", "Long", [49, 50], [48, 64], 0), R("VA AT", "Long", [51, 53, 55], [50, 67], 1)]
  }),
  "III.eleccion": S("III.eleccion", "Un acorde por dos compases; OB continuo; A7b9→IV", {
    pads: [P("V2 AT", "Long CS", 2, [55, 72], 62), P("HN a6 AT", "Long", 1, [48, 67], 56, [[61, 64]])],
    bass: [B("VC AT"), B("BSN a2 AT", "Long", [40, 60], 48), B("CB AT", "Long", [28, 45], 38, "long", [[63, 64]])],
    movement: [M("VA AT", "Long", "inner", [50, 69], 58, [0])], responses: [R("CL a2 AT", "Long", [58, 60, 62], [55, 72], 1)]
  }),

  "IV.consecuencia": S("IV.consecuencia", "Silencios 2/4/6; Asus4→Am pivote a F", {
    pads: [P("V2 AT", "Long CS", 2, [55, 72], 62), P("VA AT", "Long CS", 1, [48, 67], 56)],
    bass: [B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Long CS", "inner", [48, 67], 56, [0])], responses: [R("BSN a2 AT", "Long", [4, 8], [45, 60], 0), R("OB a2 AT", "Long", [7, 8], [62, 72], 1)]
  }),
  "IV.decision": S("IV.decision", "HN reposa 13–16; C7–F; V1+CL confirma 17–20", {
    pads: [P("V2 AT", "Long", 2, [55, 74], 62), P("HN a6 AT", "Long", 1, [48, 69], 56, [[17, 20]])],
    bass: [B("VC AT", "Long", [40, 60], 48, "long", [[9, 12], [17, 20]]), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Long", "inner6", [50, 69], 58, [0, 1])]
  }),
  "IV.A": S("IV.A", "V1 continuo; GTR sale tras 28; engaño A7–Bb en 36–37", {
    pads: [P("V2 AT", "Long", 2, [55, 74], 63), P("HN a6 AT", "Long", 1, [48, 69], 56)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Spiccato", "six8", [50, 69], 58, [0, 1, 2, 1, 2, 1])],
    responses: [R("OB a2 AT", "Long", [24, 32], [62, 76], 0), R("CL a2 AT", "Long", [28, 36], [55, 72], 1)]
  }),
  "IV.desarrollo": S("IV.desarrollo", "Rotación VA/VC/CL/HN; D7–Gm 48–49; A7 de retorno", {
    pads: [P("V1 AT", "Long CS", 1, [55, 74], 62, [[37, 44]]), P("V2 AT", "Long", 2, [55, 74], 62), P("HN a6 AT", "Long", 1, [48, 65], 55, [[37, 48]])],
    bass: [B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Long", "inner6", [55, 74], 62, [0, 1])], responses: [R("OB a2 AT", "Long", [40, 44], [60, 72], 0)]
  }),
  "IV.reconstruccion": S("IV.reconstruccion", "Capas cada cuatro; G7 color; F# anticipado; SYN sale tras 64", {
    pads: [P("V2 AT", "Long", 2, [55, 79], 65), P("CL a2 AT", "Long", 1, [52, 72], 60), P("BSN a2 AT", "Long", 1, [40, 62], 49), P("HN a6 AT", "Long", 1, [48, 67], 55, [[57, 60]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Spiccato", "six8", [50, 72], 59, [0, 1, 2, 1, 2, 1])]
  }),
  "IV.climax": S("IV.climax", "Cuivre solo 81–82; G/A7 en 81; PAC en 82; CYM/TIMP", {
    pads: [P("CL a2 AT", "Long", 1, [52, 72], 60), P("BSN a2 AT", "Long", 1, [40, 62], 49), P("TRB a2 AT", "Long", 1, [40, 64], 50, [[69, 76]]), P("TRB a2 AT", "Tenuto", 1, [40, 64], 50, [[77, 80]]), P("TRB a2 AT", "Long Cuivre", 1, [40, 64], 50, [[81, 82]]), P("TBA AT", "Long", 1, [28, 48], 38, [[69, 76]]), P("TBA AT", "Tenuto", 1, [28, 48], 38, [[77, 82]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Spiccato", "six8", [60, 81], 68, [0, 1, 2, 1, 2, 1], [[69, 76]]), M("VA AT", "Spiccato", "two6", [50, 72], 60, [0, 2], [[69, 76]]), M("V2 AT", "Marcato Attack", "two6", [60, 84], 69, [0, 2], [[77, 82]]), M("VA AT", "Marcato Attack", "two6", [50, 74], 60, [0, 1], [[77, 82]])]
  }),
  "IV.liberacion": S("IV.liberacion", "Retirada; HN vuelve 85; A7 90→D5 de V", {
    pads: [P("V2 AT", "Long", 2, [55, 74], 62), P("HN a6 AT", "Long", 1, [48, 67], 55, [[85, 90]]), P("TRB a2 AT", "Long", 1, [40, 60], 48, [[83, 84]]), P("TBA AT", "Long", 1, [28, 45], 38, [[83, 84]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Long", "inner6", [50, 69], 58, [0, 1])], responses: [R("V1 AT", "Long CS", [84, 88, 90], [60, 76], 1)]
  }),

  "V.intro": S("V.intro", "D5→D mayor en 2; FL presenta M2 en 5; HN responde 7–8", {
    pads: [P("V2 AT", "Long", 2, [58, 76], 64), P("VA AT", "Long", 1, [50, 69], 58), P("CL a2 AT", "Long", 1, [52, 69], 58), P("BSN a2 AT", "Long", 1, [40, 60], 48)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38)], movement: [M("VA AT", "Long", "inner", [50, 69], 58, [0])]
  }),
  "V.A": S("V.A", "V1 cubre todos los huecos; HN por bloques; D/A–A7", {
    pads: [P("V2 AT", "Long", 2, [58, 76], 64), P("CL a2 AT", "Long", 1, [52, 69], 58), P("BSN a2 AT", "Long", 1, [40, 60], 48)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Spiccato", "half", [50, 69], 58, [0, 1, 2, 1], [[9, 16]]), M("VA AT", "Long", "inner", [50, 69], 58, [0], [[17, 24]])],
    responses: [R("FL a2 AT", "Long", [10, 18, 22], [67, 79], 0), R("OB a2 AT", "Long", [14, 24], [62, 76], 1)]
  }),
  "V.B": S("V.B", "D7–G; C→E en 34 sin B; A7 prolongado", {
    pads: [P("V2 AT", "Long", 2, [55, 74], 62), P("HN a6 AT", "Long", 1, [48, 67], 55, [[37, 40]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Long", "inner", [55, 74], 62, [0], [[33, 40]])], responses: [R("FL a2 AT", "Long", [28, 32, 38], [67, 79], 0), R("V1 PERF", "Performance", [26, 30, 36, 40], [62, 79], 1)]
  }),
  "V.retransition": S("V.retransition", "Pedal A; imitación M1/M2; TIMP/CYM→49", {
    pads: [P("CL a2 AT", "Long", 1, [53, 72], 60), P("BSN a2 AT", "Long", 1, [40, 60], 48)],
    bass: [B("VC AT", "Long", [40, 57], 49), B("CB AT", "Long", [28, 45], 40), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 78], 67, [0, 1, 2, 1]), M("VA AT", "Spiccato", "quarter", [53, 72], 60, [0, 2, 1, 2])],
    responses: [R("FL a2 AT", "Staccato", [42, 46], [69, 81], 0), R("OB a2 AT", "Long", [44, 48], [62, 76], 1), R("CL a2 AT", "Long", [41, 45], [57, 72], 2)]
  }),
  "V.A_double_prime": S("V.A_double_prime", "Clímax amplio sin Cuivre; PAC 63–64; TPT D5", {
    pads: [P("CL a2 AT", "Long", 1, [52, 72], 60), P("BSN a2 AT", "Long", 1, [40, 62], 49), P("TRB a2 AT", "Long", 1, [40, 64], 50), P("TBA AT", "Long", 1, [28, 48], 38)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("V2 AT", "Spiccato", "eighth", [60, 81], 68, [0, 1, 2, 1], [[49, 56]]), M("VA AT", "Spiccato", "quarter", [50, 72], 60, [0, 2, 1, 2], [[49, 56]]), M("V2 AT", "Marcato Attack", "half", [60, 81], 68, [0, 2, 1, 2], [[57, 64]]), M("VA AT", "Marcato Attack", "quarter", [50, 72], 60, [0, 1, 2, 1], [[57, 64]])]
  }),
  "V.coda_intima": S("V.coda_intima", "GTR sin arpegio; B→A en 68; C cicatriz; orquesta responde", {
    pads: [P("V2 AT", "Long CS", 2, [55, 74], 62), P("VA AT", "Long CS", 1, [50, 69], 58)],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38), B("BSN a2 AT", "Long", [40, 60], 48)],
    movement: [M("VA AT", "Long CS", "inner", [50, 69], 58, [0])], responses: [R("CL a2 AT", "Long", [66, 68], [55, 72], 0), R("OB a2 AT", "Long", [70, 72], [62, 76], 1)]
  }),
  "V.coda_final": S("V.coda_final", "FL/OB reposan 76; TPT reposa 79; PAC D en 80, sin fade", {
    pads: [P("CL a2 AT", "Long", 1, [52, 72], 60), P("BSN a2 AT", "Long", 1, [40, 62], 49), P("V2 AT", "Long", 2, [58, 79], 66, [[77, 80]]), P("VA AT", "Long", 1, [50, 72], 60, [[77, 80]]), P("TRB a2 AT", "Long", 1, [40, 64], 50, [[73, 78], [80, 80]]), P("TBA AT", "Long", 1, [28, 48], 38, [[73, 78], [80, 80]])],
    bass: [B("VC AT"), B("CB AT", "Long", [28, 45], 38)],
    movement: [M("V2 AT", "Marcato Attack", "half", [60, 79], 67, [0, 2, 1, 2], [[73, 76]]), M("VA AT", "Marcato Attack", "quarter", [50, 72], 60, [0, 1, 2, 1], [[73, 76]])]
  })
};

export const active = (when, localBar) => !when || when.some(([a, b]) => localBar >= a && localBar <= b);
