# EL ATLAS DE LA ÚLTIMA LUZ

Álbum instrumental original en cinco movimientos, escrito como un único arco continuo dentro de un solo proyecto de REAPER.

**Duración musical:** 14:58,545.  
**Archivo completo:** 15:03,545, incluidos 5 s de cola natural.  
**Formato:** WAV estéreo, 24 bits, 48 kHz.

## Concepto

Una cartógrafa descubre un atlas que representa vínculos, no lugares. Intentar conservar su luz en solitario borra recuerdos; la transformación consiste en convertir ese descubrimiento en una red compartida. El recorrido musical es pregunta, avance, pérdida, cambio y regreso transformado.

Las referencias estéticas —fantasía y descubrimiento, impulso heroico y melodía memorable, profundidad emocional y modernidad— orientan el carácter sin reutilizar melodías o arreglos existentes.

## Movimientos y plan tonal

| N.º | Título | Compases globales | Tempo y métrica | Duración escrita | Recorrido tonal y función |
|---|---|---:|---|---:|---|
| I | La costa que no estaba en el mapa | 1–56 | 84, 4/4 | 2:40,000 | Re dorio; descubrimiento, región de Sol y apertura a La7. |
| II | Correr hacia el trueno | 57–152 | 132, 4/4 | 2:54,545 | Re mayor con intercambio modal; impulso, clímax y cadencia final rota hacia Re menor. |
| III | El nombre que falta | 153–216 | 60, 3/4 | 3:12,000 | Re menor, recuerdo en Fa y colores napolitanos; crisis, ausencia y elección suspendida. |
| IV | La herida aprende a arder | 217–306 | 90 por negra, 6/8 | 3:00,000 | Re menor → Re dorio → Re mayor; transformación y clímax global en 77–82. |
| V | Un cielo para volver | 307–386 | 100, 4/4 | 3:12,000 | Re mayor; regreso temático, coda íntima con cicatriz modal y cadencia auténtica final. |

No hay compases añadidos entre movimientos. Las dominantes finales de I–IV resuelven directamente en el compás inicial siguiente.

## Motivos compartidos

- **M1 — Umbral:** dos corcheas de anacrusa, salto ascendente de cuarta y contorno de pregunta. Aparece primero incompleto, se amplía, se fragmenta, se invierte en la crisis y vuelve completo en el finale.
- **M2 — Impulso:** salto inicial de quinta, respuesta cantable y último salto ascendente. Se disminuye para movimiento, se superpone con M1 y pierde deliberadamente su resolución en II–III antes de recuperarla.
- **M3 — Fisura:** unísono, dos segundas descendentes y un silencio escrito. Su rearmonización expresa la pérdida; su inversión genera el Tema de la Decisión en IV y su tercera se transforma en mayor en V.

Cada movimiento utiliza un único tema principal derivado de este material. Las cadencias, retransiciones, llegadas y silencios se planificaron antes de escribir el MIDI.

## Orquesta y apoyos

La plantilla contiene **21 pistas instrumentales y 6 buses vacíos**. Spitfire Symphony Orchestra domina mediante maderas, metal, cuerdas, timbales, arpa y celeste; Symphony Series Cymbal 1 se reserva para dos llegadas.

- **Guitarra clásica:** I 25–28, II 41–48, III 9–12, IV 21–28 y V 65–68. Las líneas y arpegios llevan cuerda, traste, posición y digitación; la orquesta mantiene armonía y bajo.
- **Síntesis moderna:** I 33–36, II 1–8 y 57–64, III 37–44 y 49–52, IV 53–64. No interviene en el V ni en los clímaxes. ReaSynth queda filtrado, sin refuerzo de graves; ReaEQ cierra el filtro en III 49–52 y lo abre en IV 61–64.
- **Reserva orquestal:** trompetas, cuivre y percusión se guardan para las llegadas escritas. El máximo de densidad y agresividad corresponde al IV; el V culmina por completitud temática y tonal.

## Revisión y control técnico realizado

- Revisión compositiva independiente antes del MIDI y segunda revisión tras corregir armonía, registros, digitación, respiración y técnicas incompatibles.
- **78 comprobaciones estáticas**, **48 pruebas** del generador/motor y validación específica de 35 entradas de conducción de voces.
- 59 cortes de aire de viento/metal verificados; guitarra con 194 notas y String Force; monofonía y keyswitches comprobados en los datos finales.
- **36 renders por sección** revisados mediante nivel, espectro, actividad MIDI, correlación y continuidad. Sin clipping ni desapariciones no escritas detectadas.
- Se redujo específicamente el redoble de II 69–72: el clímax posterior lo supera en aproximadamente 1,7 dB RMS y 5,8 dB de pico.
- Timbales comprobados mediante renders: D = 50 ≈ 74 Hz, A = 57 = 110 Hz y G = 55 ≈ 99 Hz.
- Máster completa: **pico de muestra −2,68 dBFS**, **RMS −28,22 dB**, **0 muestras clipeadas**, correlación estéreo **0,415**. RMS y pico de muestra no equivalen a LUFS ni true peak.

## Archivos

- Proyecto: `El Atlas de la Ultima Luz.rpp`.
- Máster: `renders/El Atlas de la Ultima Luz - album.wav`.
- Movimientos: `renders/movimientos/`.
- Renders de secciones: `renders/secciones/`.
- Datos de control: `qa/`, `out/validation.json` y `out/score-summary.json`.
- Arquitectura y revisiones: `00-direccion.md` a `08-revision-secciones.md`.

## Limitaciones pendientes

1. **Falta la aprobación mediante escucha humana.** Las mediciones y el análisis estático no demuestran por sí solos memorabilidad, naturalidad, emotividad ni equilibrio definitivo. La máster entregada es técnicamente completa, pero su aprobación artística queda pendiente.
2. Algunas líneas íntimas usan VC de sección o HN a6, no solistas reales. Es una decisión explícita de plantilla que debe evaluarse de oído.
3. Las digitaciones de guitarra son físicamente coherentes en la validación estática, pero no han sido comprobadas por un guitarrista.
4. Los perfiles de CC y latencia combinan documentación y ajustes previos; no se ha realizado una calibración exhaustiva nueva de cada patch. Los renders prueban funcionamiento, no una respuesta ideal en todos los registros.
5. Las articulaciones iniciales se escriben antes que las notas dentro del mismo tick y las primeras notas suenan en el render; no se hizo una confirmación visual independiente de la articulación iluminada en Kontakt.
6. La claridad de algunas segundas graves, los microcruces legato, la síntesis y la jerarquía M1/M2 requieren escucha en contexto. No se aplicó normalización, limitación o corrección de mezcla para ocultar problemas compositivos.
