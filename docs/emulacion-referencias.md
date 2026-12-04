# Estudio de emulación de grabaciones de referencia (25 nov 2026)

Objetivo: aprender a tocar con MIDI nuestros instrumentos virtuales imitando grabaciones reales. Se mide cada
grabación nota a nota, se calibra cómo responde cada instrumento a cada controlador, se genera el MIDI que debería
reproducir la medida, se renderiza, se vuelve a medir y se corrige (bucle cerrado de 2–3 iteraciones).

Los audios y partituras de referencia están en `reference-audio/` (ignorado por git; solo para medir). Los
proyectos de REAPER, renders y mediciones están en `A:\CERBATANA\Ableton\2026-11-25 Emulacion referencias\`.

## Proyectos para escuchar

En cada proyecto, la pista `REF` es la grabación original, alineada en el tiempo con las emulaciones. Los
volúmenes ya están igualados a oído aproximado por nivel medio. Para comparar, pon en solo `REF` y una emulación.

| Proyecto | Fragmento | Pistas |
|---|---|---|
| `01 Pachelbel/Pachelbel emulacion.rpp` | 0–42 s (frase de notas largas y corcheas) | SSO SVN PERF, SSO SVN PERF B, LLP VN, STRAD VN, SWAM VN, SWAM VN INT (con afinación expresiva) |
| `02 Bach Double/Bach Double emulacion.rpp` | compases 1–16 (192 semicorcheas, ♩≈147) | SSO PERF SHORT, SSO SPIC, STRAD DET, SWAM DET |
| `03 Il Silenzio/Il Silenzio emulacion.rpp` | pieza entera (103 notas) | SSO TPT PERF, SWAM TPT (`SSO TPT PERF PB` silenciada: prueba fallida) |
| `04 Barber Adagio/Barber Adagio emulacion.rpp` | compases 1–19 (Dudamel 10–152 s) | 7 líneas de secciones SSO Performance (Vn2 y Vc divididos) |
| `05 Holberg Air/Holberg Air emulacion.rpp` | Air, compases 1–15 (1.ª vez, directo 682–762 s) | 9 líneas de secciones SSO Performance (divisi en pistas A/B) |
| `06 Tchaikovsky Serenata/Tchaikovsky Serenata emulacion.rpp` | introducción, compases 1–16 (NCO 22,5–69 s) | 9 líneas SSO: cada sección en 2 voces; se quitaron 7 notas de cuerdas triples/cuádruples |

Il Silenzio: la referencia es trompeta con orquesta; las emulaciones son solo la trompeta.

## Cómo se hizo (herramientas en `scripts/emulation/`)

| Paso | Script |
|---|---|
| Detección de pitch, niveles, espectrograma | `audio_tools.py` |
| Transcripción monofónica, limpieza | `transcribe_mono.py`, `clean_notes.py` |
| Alineación partitura-audio (DTW por croma), refinado de ataques | `align_score.py`, `refine_onsets_mono.py` |
| Rasgos por nota (forma, vibrato, transiciones) | `ref_features.py`; dentro de una mezcla: `ref_features_informed.py` |
| Calibración de instrumentos (CC1/CC11/vibrato/legato/ataques; notas cortas) | `calib_gen.py` + `calib_measure.py`; `calib_shorts.py` |
| Generación de MIDI desde la medida | `perform.py` (líneas legato), `perform_shorts.py` (rápidas), `perform_ensemble.py` (secciones) |
| Bucle: generar → render → medir → corregir | `iterate.sh`, `compare.py` |
| Macrodinámica (crescendos/diminuendos) | `macro_dynamics.py` |
| Recetas de CC por tipo de nota; gráfica de comparación | `recipe.py`, `plot_compare.py` |

Modelos medidos de cada instrumento: `instruments_violin.json`, `instruments_violin_shorts.json`,
`instruments_trumpet.json`, `instruments_sections.json`.

## Lo que dicen las grabaciones (medido)

### Violín solista lento (Pachelbel, Stringspace)
- Notas largas (≥0,9 s): entran ~7,6 dB por debajo de su pico, el pico cae a mitad de nota (messa di voce) y salen
  ~7,5 dB por debajo.
- Notas medias (0,3–0,9 s): entran −6 dB y crecen hasta el final (pico al 80 %): empujan hacia la siguiente.
- Vibrato en notas pisadas: ±7,5–10 cents a ~5,6 Hz, desde el principio de la nota. Cuerdas al aire: ±2–4 cents.
- Transiciones: bajada de nivel −4 a −8 dB (mediana −6) entre notas; las de cambio de arco, −7 a −10 dB.
- Rango dinámico de la frase: 14 dB (p5–p95).
- Afinación: toda la grabación +13 cents (La≈443); la sensible (Do#) +16 c más alta que el resto, la 4.ª (Sol) −6 c,
  la 3.ª mayor (Fa#) +6 c. Es afinación expresiva, no error.
- Imitada en SWAM con un pitch bend por nota (rango ±2 st): la correlación de afinación nota a nota con la
  grabación sube de 0,37 a 0,78 (error mediano 6,4 → 3,2 c). Pista `SWAM VN INT`.

### Violín solista rápido (Bach Double, Hahn)
- 16 a ~100 ms (♩≈147 con variaciones de ±4 bpm por par de compases).
- Articulación: bajada entre notas −6,7 dB de mediana (p25 −8,9, p75 −4,8): détaché separado, no legato.
- Sin acento de pulso: la primera semicorchea de cada tiempo está +0,1 dB sobre la media (±1 dB en todo el compás).
- Tempo estable: 140–155 por compás (±4 %), con el primer compás más lento (135) y el 18 (131), un final de
  frase; no hay ritardandos largos.

### Trompeta solista (Il Silenzio, Venema)
- ♩≈58 (52–63 por compás); 9 respiraciones de 0,25–0,74 s sin silencios escritos.
- Vibrato ±8 c a ~6 Hz en notas largas. En la mitad de las notas largas el vibrato entra tarde: entre 0,6 y 2,4 s
  después del ataque, más tarde cuanto más larga es la nota («vibrato is golden»).
- Notas medias crecen hacia el final (pico al 86 %).
- Agógica: dentro de la frase ♩≈58–62; los compases de final de frase (8, 12, 14–16, 20, 24) bajan a 52–56
  (−6 a −10 %).

### Orquesta de cuerda (Barber, Holberg, Tchaikovsky): macrodinámica
| Obra | Rango p5–p95 | Crescendos: duración / subida / ritmo | Diminuendos: duración / bajada |
|---|---|---|---|
| Barber (Dudamel) | 26 dB | 3,8 s / 6,7 dB / 1,7 dB/s | 5,0 s / 5,6 dB |
| Holberg (en directo) | 28 dB | 4,7 s / 10,8 dB / 2,3 dB/s | 4,2 s / 9,1 dB |
| Tchaikovsky (NCO) | 34 dB | 3,5 s / 8,1 dB / 2,8 dB/s | 3,6 s / 8,0 dB |

- Los crescendos suben **lineales en dB** (el último 30 % del tiempo lleva el 29–34 % de la subida).
- Los diminuendos **se sostienen y caen al final**: el último 30 % del tiempo lleva el 53–60 % de la bajada.
- Cuidado: los audios de YouTube pueden venir comprimidos; los rangos son un mínimo.
- Gráfica: `macrodinamica_cuerdas.png` en la carpeta del estudio.
- Holberg Air (directo) frente a las secciones SSO con la misma macrodinámica: la grabación tiene 3 dB más de
  graves (60–250 Hz) y 2,4 dB menos de agudos (>2 kHz) respecto a los medios; subir chelos/contrabajos 2–3 dB
  corrigió la mitad de los graves.
- Consecuencia para el MIDI: dibujar el crescendo como recta en dB a través de la tabla de calibración del
  instrumento (no recta en valor de CC), y el diminuendo como curva que aguanta y cae.

## Cómo responden los instrumentos (calibración)

(Ver los JSON de modelos para las tablas completas.)

- **SSO Solo Violin Performance**: CC1 ≈ 37 dB de rango; CC21 se comporta como fundido sin vibrato/vibrato
  (0–50 ≈ sin vibrato, ≥75 ≈ ±15 c); velocity en notas solapadas: 10 = portamento, 30–70 = ligado rápido,
  ≥90 = cambio de arco (bajada −8 dB). El tono ligado llega ~190–260 ms después del note-on: hay que adelantar
  las notas ligadas ~0,18–0,22 s. Ataques: velocity 20 = lento (−3 dB a 190 ms), ≥80 = rápido con acento.
- **SSO Solo Violin All techniques** (fast): Long no sirve en semicorcheas (suena 20 dB más bajo); Spiccato y
  Staccato: el nivel lo da la velocity (30→127 ≈ 24 dB), CC1 no hace nada.
- **SSO Solo Violin Performance con notas cortas separadas**: habla bien en rápido, nivel por CC1, separación
  −7/−8 dB: el más parecido al détaché de Hahn junto con SWAM.
- **LLP Solo Violin**: CC1 ~31 dB en escalones; CC11 no hace nada, CC7 sí (curva muy empinada); ataque lento
  (−6 dB a 180–480 ms); el vibrato va en la muestra (más ancho que la referencia: ±10 c).
- **Stradivari Violin** (preset por defecto: Virtuoso en C1; Détaché D1, Staccato E1, Pizz F1): CC14 vibrato
  continuo ±1→±18 c que crece solo en ~0,8 s; velocity ≥105 = ataque marcato rápido, por debajo ataques muy lentos.
- **SWAM Violin 3**: CC11 ≈ 34 dB (dinámica y timbre), CC1 vibrato continuo (50 → ±14 c, 127 → ±33 c),
  latencia ~45 ms; velocity en ligado = tiempo de portamento (70–110 más rápido).
- **SSO Trumpet Solo Total Performance**: CC1 ~20–24 dB con meseta entre 40 y 80; CC21 por zonas: ≤5 flutter,
  15–35 sin vibrato, ≥65 vibrato de solo ±4–5 c (no llega al vibrato de Venema); toda transición ligada baja
  −10 dB; ataque −6 dB a ~110 ms. No responde al pitch bend (la prueba de vibrato por pitch bend no cambió nada).
- **SWAM Trumpet**: CC11 ~25 dB y mucho brillo arriba; vibrato CC1 muy profundo (40 → ±18 c, 60 → ±38 c, no pasar
  de ~40); velocity ≥70 en ligado = ligado instantáneo.
- **Secciones SSO Performance** (Vn1, Vn2, Va, Vc, Cb): CC1 ~25–36 dB; CC21 sección ±1,5 → ±3,5 (50–70) → ±6–9 c
  (≥80); ligado lento: el tono llega 200–370 ms después del note-on (Vn1 el más lento); ataques −6 dB a 100–250 ms.

## Retardos: dependen del intervalo, la velocity y la dinámica, pero hay que medirlos en contexto

Rejilla medida con pares de notas aislados (`00 Calibracion/latencias`, `scripts/emulation/latency_tables.json`),
tiempo hasta que llega el tono de la nota ligada:

| Instrumento | +1 st | +2 | +4 | +7 | −2 | −5 |
|---|---|---|---|---|---|---|
| SSO Solo Violin | 190–280 ms | ~240 | ~330 | ~400 | ~270 | 290–475 |
| SSO Violins 1 | 150–240 | 260–380 | 320–440 | 420–520 | 220–360 | 370–510 |
| SSO Celli | 210–275 | 220–370 | 360–500 | 370–480 | 260–355 | 390–520 |
| SSO Trumpet | 90–175 | 180–330 | 200–300 | 140–215 | 255–380 | 365–495 |

Ataques desde silencio (−6 dB del nivel sostenido): SSO Solo Violin 35–100 ms con velocity 20 y 12–25 ms con
velocity ≥110 (con acento de +6 a +17 dB); secciones de violín 70–170 ms; trompeta ~20–30 ms (más con velocity 127).

**Pero aplicar esa tabla nota a nota empeoró la puntualidad dentro de la frase** (Pachelbel, SSO Solo Violin:
dispersión de 25 a 35 ms; los saltos grandes llegaban 90 ms antes). Dentro de una frase el retardo de SSO crece mucho
menos con el intervalo que en notas aisladas. Lo que funcionó: un adelanto fijo por tipo de transición más una pequeña
corrección por clase de intervalo aprendida de los propios renders (saltos de 3–5 st, 14 ms menos; de 6 o más,
28 ms menos). Resultado: cambios de arco de −35 ms a 0 ms de error mediano; ligado −10 ms; dispersión 25 ms.

## Resultado de la emulación (medido sobre los renders)

Error de nivel por nota (RMS, tras quitar la diferencia global), correlación de la dinámica de frase,
vibrato medio (render / referencia).

| Pieza | Instrumento | Nivel por nota | Frase | Vibrato |
|---|---|---|---|---|
| Pachelbel | SSO Solo Violin (forma en CC11) | 1,0 dB | 0,95 | 6,3 / 6,6 c |
| Pachelbel | SSO Solo Violin B (forma de nota ×2,4 en CC11) | 1,6 dB | 0,94 | 6,0 / 6,6 c |
| Pachelbel | LLP | 0,8 dB | 0,96 | 10,3 / 6,6 c (no controlable) |
| Pachelbel | Stradivari | 1,3 dB | 0,95 | 4,3 / 6,6 c |
| Pachelbel | SWAM | 1,4 dB | 0,96 | 8,6 / 6,6 c |
| Bach | SSO Spiccato (velocity) | 1,7 dB | 0,98 | separación −5,1 / −6,7 dB |
| Bach | SSO Performance cortas | 2,4 dB | 0,97 | −5,4 / −6,7 dB |
| Bach | Strad Détaché | 2,1 dB | 0,96 | −5,0 / −6,7 dB |
| Bach | SWAM | 2,2 dB | 0,97 | −6,1 / −6,7 dB |
| Il Silenzio | SSO Trumpet | 2,8 dB | 0,84 | 4,0 / 7,8 c |
| Il Silenzio | SWAM Trumpet | 1,8 dB | 0,94 | 7,0 / 7,8 c |
| Barber 1–19 | Secciones SSO (macrodinámica) | 0,82 dB (por segundo) | 0,99 | — |
| Holberg Air | Secciones SSO (macrodinámica) | 0,96 dB (por segundo) | 0,99 | — |
| Tchaikovsky intro | Secciones SSO (macrodinámica) | 1,07 dB (por segundo) | 0,96 | — |

Las medidas dicen que el nivel y la dinámica se imitan bien en todos; la forma interna de la nota se imita peor en
SSO (correlación 0,57) que en SWAM, LLP o Stradivari (~0,76): las muestras de SSO traen su propia oscilación de
±4 dB. Exagerar la forma de nota en CC11 (×2,4, pista B) la sube a 0,60–0,65; también probé llevarla a CC1 y fue
peor (0,31–0,48). **Lo que suena mejor lo decide tu oído**: estas cifras no lo garantizan.

## Matices escritos frente a nivel real (conjuntos)

Nivel medio de la grabación según el matiz vigente en la partitura (relativo al más fuerte del fragmento):
- Holberg Air: p −7,6 dB, mf −3,6 dB, f 0 dB (el pp final, −20 dB).
- Barber 1–19: pp −6 dB respecto a p; mf no sube sobre p.
- Tchaikovsky intro: f ≈ ff (−1,8 dB); el fff es un acorde aislado seguido de silencio, el promedio no sirve.
- Regla aproximada: p → f ≈ 7–8 dB; cada escalón de matiz ≈ 3–4 dB, y el músico no siempre sube cuando la
  partitura sube (ff ≈ f en Tchaikovsky).
- Ojo: el generador normaliza cada fragmento para que su momento más fuerte caiga en CC1 ≈ 100, así que los valores
  de CC1 por matiz no son comparables entre obras (Barber pp sale en CC1 ≈ 60 porque el fragmento no pasa de mf).

## Cómo se emularon los conjuntos
- Partitura leída de los vídeos (Barber, Holberg) o del PDF de IMSLP (Tchaikovsky); tiempo de cada compás/acorde en
  la grabación objetivo (Barber: alineación audio-audio por croma del vídeo de partitura con Dudamel).
- Cada voz dividida en su propia pista SSO Performance (son legato monofónico; los acordes de una sección van en 2
  pistas).
- CC1 de todas las secciones sigue la curva de sonoridad de la grabación (solo mientras suena alguna nota), con
  pequeñas diferencias por sección; se corrige segundo a segundo con el render (3 iteraciones).
- No se ha imitado todavía el equilibrio fino entre secciones ni la forma de cada nota en el conjunto: solo la
  macrodinámica y el reparto por bandas.

## Segunda vuelta: solistas «rotos» y ataques largos (25 nov, día)

Tras la primera escucha, el usuario dijo que el violín y la trompeta SSO «suenan rotos», que los ataques eran lentos en
los pasajes rápidos y que el Stradivari hacía glissandos. Se investigó con microtests de 2–3 notas en
`00 Calibracion/` (sso_fast_lab, sso_tpt_lab, strad_lab). Los informes, en `reference-audio/analysis/`, son:
`sso_pasajes_rapidos.md`, `sso_opciones_ocultas.md`, `sso_v4.md`, `sso_trompeta_reglas.md` y `strad_reglas.md`.

Lo que se nos escapaba, por orden de efecto:
1. **Ataques largos fabricados por el generador** (violín SSO).
   - El CC11 copiaba la subida de nivel de cada nota de la REF, que es el swell musical y además está medido sobre
     la mezcla. Resultado: fundidos de 4–9 dB en 190–340 ms al empezar la nota.
   - La velocity del ataque salía de ese mismo «attack_s», que crece con la duración, así que las notas largas
     atacaban a velocity 5–30.
   - En el laboratorio, la duración no cambia el ataque de la librería (velocity 20–127: 10–36 ms de −15 a −3 dB);
     la rampa de CC11 lo alargaba de 28 a 258 ms.
   - Regla: **el ataque se elige por tipo de articulación, nunca por la duración; el swell va después y empieza como
     mucho 3 dB por debajo**. Herramienta: `scripts/emulation/fast/attack_harmonic.py`, que mide la envolvente sobre
     los armónicos de la nota. En la REF no es fiable para Re, Fa# y La, porque el acompañamiento comparte
     parciales.
2. **El micro del patch.** SSO carga solo el Tree. Para un solista hay que usar el Close (`fx_params` Mic 1/2/3 =
   1/0/0): ligado en 110–125 ± 5–15 ms frente a 150–240 ± 30–43.
3. **Umbrales del patch:**
   - «Legato overlap» de 55 ms: un hueco menor liga, así que para atacar hace falta un hueco de 80 ms. En Bach,
     las semicorcheas separadas 17 ms se tocaban como ligado.
   - El CC21 elige el juego de transiciones: un valor por pasaje.
   - Zonas de velocity del ligado: 1–19 portamento, 20–84 dedo, 85–127 arco.
4. **Nivel por altura:** el violín SSO viene en zonas de tono entero que difieren hasta 8 dB. Se corrige por altura
   con CC11.
5. **Trompeta SSO:** el CC1 se usaba como fader nota a nota y cruzaba capas (≤ 20 / 30–80 / ≥ 90). Ahora el CC1 va
   lento dentro de 40–80 y el nivel por CC11, con corrección fija por altura.
6. **Stradivari:** en Virtuoso, un hueco de 60 ms o menos se toca como ligado, y si además la velocity es 105 o más,
   ese ligado lleva portamento. De ahí los glissandos. Reglas: ataques a velocity 90 con al menos 100 ms de hueco;
   détaché con CC1 ≥ 80 y dinámica por CC11.

Límites reales de la librería, comprobados:
- **Violín solista SSO:**
  - un solo juego de transiciones (ff, con vibrato, una toma, sin runs);
  - el ligado de dedo tarda 85–127 ms en dar el tono;
  - todo ataque cae 4–9 dB entre 80 y 280 ms al pasar a la muestra sostenida;
  - Fa#4, Sol4 y Si4 necesitan velocity 80–100 o más para atacar rápido;
  - los longs de `All techniques` ignoran la velocity.
- **Sin comprobar:** `Solo Violin - Long` (Individual), que tiene que cargarlo el usuario.
- **Opciones del panel:** ninguna explica el «suena roto» (Hall trigger, Purge, «Utilise TM» = Sync to Tempo).
- **Tiempo real = offline**, salvo en el primer pase tras abrir el proyecto: lo evita un calentamiento mudo de
  6 notas con CC11 0 en 0–1,1 s.

Pistas nuevas de esta vuelta (las viejas se borraron después; el estado actual está en la tercera vuelta):

| Proyecto | Pistas |
|---|---|
| Pachelbel | `SSO SVN v3`, `SSO SVN v3 C` (Close), `SSO SVN v4 C` (nivel por altura), **`SSO SVN v5 C`** (ataques rápidos), `SSO SVN v5 C R` (con relleno tras el ataque), `STRAD VN v2` |
| Bach Double | `SSO SVN v3 C` + `SSO SVN v3 C AT` (spiccato en All techniques), `STRAD DET v2` |
| Il Silenzio | `SSO TPT v2`, `SSO TPT v2 C`, `SWAM TPT v2` |

Nada de esto está validado de oído todavía.

## Tercera vuelta: escucha de v5 en Pachelbel (25 nov, tarde)

El usuario comparó `SSO SVN v5 C` con la referencia. Dijo que no estaba bien en absoluto:
- hay notas que no duran lo que deben;
- la referencia es mucho más continua y liga con naturalidad, sin «ese ataque que suena como a que le falta aire»;
- el vibrato es a veces exagerado y a veces falta;
- hay saltos de microdinámica que parecen un bug;
- desde el compás 7 suena peor que antes del compás, en todas las versiones.

**Las notas estaban mal en todas las versiones.** La lista venía de la transcripción de la REF, no de la partitura.
Al compararla con la partitura de Mutopia (violín I, compases 3–10) y con el seguimiento de altura de la REF:
- **Notas partidas.** En la REF son una sola nota continua: Do#5 en 6,49 s, 11,73 s y 14,48 s, y Fa#4 en 33,59 s. El
  generador las re-atacaba en mitad de la nota.
- **Falta el La4 del compás 8.** Debería entrar en 30,30 s; en su lugar el MIDI dejaba 0,54 s de silencio.
- **Sobra un Si3 de 70 ms** en 36,63 s. Era el subarmónico del Fa#5, que en realidad empieza en 36,58 s.

Lista corregida: `reference-audio/analysis/pachelbel_score_0_42.json` (45 notas), con los rasgos de la REF en
`pachelbel_feat_score_0_42.json`. Regla: **una transcripción automática se revisa contra la partitura antes de
generar nada**, porque una nota partida suena como un re-ataque, es decir, como un bug.

**Medida micro nueva:** `scripts/emulation/fast/micro_compare.py`. Mide sobre los parciales de cada nota:
- el mayor salto de nivel en 50 ms;
- el hueco en cada unión;
- el escalón entre notas frente a la REF;
- la profundidad del vibrato.

Desde el compás 7 (≥ 23,4 s) da esto:

| | Hueco en la unión (mediana / p10) | Vibrato (mediana / p90) |
|---|---|---|
| REF | −3,4 / −7,3 dB | 4,2 / 18,8 c |
| `SSO SVN v5 C` | −6,2 / −14 dB (hasta −23) | **25 / 40 c** |
| `STRAD VN v2` | −5,8 / −10 dB | 3,9 / 8,5 c |
| `SWAM VN` | −4,9 / −11,3 dB | 6,0 / 10,3 c |

- **Los huecos grandes** son los ataques con hueco de 80 ms: el «le falta aire».
- **El vibrato del SSO es binario.** El CC21 da 1,4 c o 12,5 c, y ±15 c en la capa CC1 ≥ 90. En notas cortas suma
  además el movimiento de tono de las transiciones, así que queda unas seis veces más ancho que la REF desde el
  compás 7. Y donde la REF vibra mucho (Fa#4 en 40,42 s: 30 c) el SSO no vibra.

**Resultado: v6 del SSO y v3 de Stradivari y SWAM**, todas con las notas corregidas. Las uniones van ligadas sin
hueco: en el SSO, cambio de arco a velocity 100, que no desliza ni en saltos de 7 a 12 st. El vibrato y el nivel se
ajustan por nota y se corrigen con renders. Informes: `sso_v6.md` y `strad_swam_v3.md`.

Desde el compás 7:

| | Hueco (mediana / p10) | Escalón (error rms) | Vibrato (mediana) | Vibrato a ±5 c de la REF |
|---|---|---|---|---|
| REF | −3,4 / −7,3 dB | — | 4,2 c | — |
| SSO v6 C | −2,9 / −7,6 | 1,2 | 4,9 | 20 de 29 |
| Stradivari v3 | −2,0 / −3,9 | 1,0 | 5,0 | 18 de 29 |
| SWAM v3 | −1,8 / −4,3 | 0,6 | 6,8 | 24 de 29 |

Límites del vibrato:
- **SSO:** el vibrato está encendido (20–35 c) o apagado (1–5 c), sin término medio.
- **Stradivari:** en corcheas ligadas el Virtuoso da 2–6 c con cualquier control.
- **SWAM:** es el único que sigue a la REF en las notas de 15–30 c.

Las uniones de Stradivari y SWAM v3 son ahora 1,5–2 dB más continuas que la REF; hay que juzgarlo de oído.

**Versiones como tomas.** El usuario pidió quitar las pistas descartadas y que una versión nueva del MIDI sea una toma
nueva en la misma pista. Solo hay pista nueva si cambia el instrumento o el patch.
- Herramienta: `scripts/emulation/midi_takes.py` (`add`, `activate`, `merge`, `list`).
- **No usar `replace_midi`** en una pista con versiones: borra todas las tomas.
- Los `cycle.sh` y los generadores de esta tarde aún usan los nombres viejos de pista (`SSO SVN v6 C`, `STRAD VN v3`…)
  y `replace_midi`. Antes de reutilizarlos hay que cambiarlos a `midi_takes.py add`.

Estado de los proyectos (guardados; la toma activa va primero):

| Proyecto | Pista: tomas |
|---|---|
| Pachelbel | `SSO SVN`: v6 C, v5 C · `STRAD VN`: v3, v2 · `SWAM VN`: v3 · `LLP VN` |
| Bach Double | `SSO SVN`: v3 C · `SSO SVN AT` (All techniques): v3 C · `STRAD DET`: v2, v1 · `SWAM DET` |
| Il Silenzio | `SSO TPT` (Close): v2 C · `SWAM TPT`: v2, v1 |

**Cuarta vuelta (26 nov, madrugada).**

Tras escuchar las v3, el usuario dijo:
- en SWAM, las notas de 30,3–34,1 s quedaban demasiado bajas y con saltos en los bordes;
- el vibrato de SWAM estaba bien;
- el Stradivari sonaba plano y le faltaba vibrato;
- a SSO y LLP «les falta algo».

Medido con `scripts/emulation/fast/expressive_compare.py` (forma del nivel dentro de la nota, afinación, vibrato, brillo
y ruido de arco), faltaba esto:
1. **La forma de la nota.** En la REF cada nota crece hasta ~45 % (largas) o ~65 % (corcheas) y se suelta 5–6 dB antes de
   la siguiente. Nuestras notas eran planas o crecían hasta el final.
2. **La afinación expresiva:** Do#5 +20 c, Fa#4 +20, Si4 −15, Sol4 −20.
3. **Un vibrato que cambia dentro de la nota.**
4. **El brillo.** SSO y LLP tienen los parciales 4–10 unos 6–7 dB más fuertes que la REF.

Además, el nivel nota a nota medido en la mezcla no es el del violín. Objetivos comunes en
`reference-audio/analysis/pachelbel_targets_0_42.json`:
- dinámica suavizada (5 notas, ×0,5, escalones ≤ 1,5 dB);
- forma por nota en 10 segmentos;
- afinación;
- vibrato.

Tomas nuevas (informes `strad_swam_llp_v4.md` y `sso_v7.md`):

| Toma | Qué hace |
|---|---|
| `SWAM VN` v4 | Forma y dinámica nuevas; la selección ya no baja ni salta en los bordes |
| `STRAD VN` v4 | Forma y dinámica nuevas. Vibrato en notas largas, pero no en corcheas (2–6 c con todos los controles: límite de la librería) |
| `LLP VN` v2 | Notas corregidas y vibrato por nota (CC21 binario). No responde al pitch bend |
| `SSO SVN` v7 C | Forma de nota (r 0,87 en lo lento), vibrato que entra tarde en notas largas y afinación expresiva por pitch bend. El violín SSO sí responde al pitch bend: ±8192 = ±100 c |

El brillo queda pendiente del usuario. Los micros del SSO no oscurecen: el Tree no cambia el brillo y el Ambient llega
tarde. La opción es un EQ en la pista, un estante agudo de unos −6 dB desde 1,5–2 kHz.

Las versiones anteriores de SWAM en Pachelbel no se guardaron como tomas, porque la v3 usa otro ajuste de SWAM y otro
fader. Los renders y los JSON de todas las versiones siguen en `renders/` y `gen/`.

## Quinta vuelta: tocar el SSO con todos sus controles (26 nov)

El usuario miró el panel del SSO durante v7 C y dijo: «solo estás moviendo expresión y vibrato. Ni dynamics ni bow
emphasis… El vibrato lo mueves de manera binaria y el velocity también es completamente artificial». Era cierto. v7
tenía el CC1 fijo en 75, Bow Emph. en 0, el CC21 a saltos 30/100 y las velocities de una tabla por tipo de transición.
Todo iba en CC11.

### Laboratorio lab8

Script `scripts/emulation/v8/lab8.py`, medido con `lab8_measure.py` en `00 Calibracion/sso_fast_lab` (pista JOIN A,
Close). La comparación usa cancelación de onda entre renders, no solo la afinación medida.

| Control | Qué hace de verdad |
|---|---|
| Vibrato (CC21) | Conmutador de muestra entre 64 y 65. De 0 a 64 la muestra es la misma (cancelación −52…−59 dB), y de 65 a 127 también. Una rampa lenta salta una vez |
| Pitch bend sobre la muestra sin vibrato | Vibrato continuo y lineal: 10/20/35 c escritos miden 7,5/15,3/25,6 c (×0,74) |
| Dynamics (CC1) | Ganancia dentro de cada capa, con un cambio de capa seco entre 84 y 86. Si cruza con la nota sonando, reinicia la muestra y el vibrato desaparece ~0,8 s. La capa fuerte con vibrato es ~4 dB más oscura en Re5, con 20 c de vibrato y más modulación de nivel |
| Bow Emph. | Se lee en cada note-on: se puede cambiar nota a nota. Encendido en ligado de dedo: unión de −3…−5 dB en vez de −8…−10, y llega 40–175 ms más tarde. En ligado de arco: golpe previo de +4,8 dB y llegada a 316 ms en vez de 111. En ataques no hace nada |
| Velocity | Dentro de una zona no cambia la nota ligada (arco 86/100/115/127: idénticas). Elige el tipo de transición y, en los ataques, el acento |

Mapa de CC del patch (clic derecho en cada control): Dynamics 1, Expression 11, Vibrato 21, Mute 16, Bow Emph. 17.
Bow Emph. en el CC17 (`lab8d.py`): de 0 a 64 suena idéntico (cancelación −60 dB) y de 72 a 127 también. Es un
conmutador entre 64 y 72.
- Encendido en ligado de arco: llegada +95 ms, golpe de +3,5 dB en la nota vieja y 5 dB menos de ruido de arco.
- Encendido en ligado de dedo: la unión pasa de −6,3 a −2,9 dB y llega 75 ms más tarde.

Antes de conocer el CC17 se probó a moverlo por modulación de parámetros de REAPER (`link_fx_param_cc`), y Kontakt lo
aplicaba de forma errática (`lab8b.py`). Luego se probó con una envolvente de pista. El usuario la rechazó: todo control
va en el MIDI de la toma.

### Toma v8 (`SSO SVN`, activa)

Se genera con `scripts/emulation/v8/build_pachelbel_v8.py` y `cycle_v8.sh`. La toma activa es v8f: los mismos
parámetros que v8d, con Bow Emph. en el CC17 de la toma (sus uniones cancelan a −60 dB con las de v8d, que lo llevaba en
envolvente). Ya no queda ninguna envolvente de Bow Emph. ni en `SSO SVN` ni en el laboratorio.
- **Vibrato:** CC21 fijo en 30 (muestras sin vibrato). El pitch bend lleva la afinación expresiva más un vibrato continuo
  por nota, con la profundidad, la velocidad y la entrada de la REF. En las notas largas el vibrato entra suave, llega
  al máximo hacia la mitad y se estrecha al final. Baja en cada cambio de dedo. La fase es continua entre notas.
- **Dynamics:** el CC1 lleva la dinámica de frase (52–84, capa suave). El CC11 lleva la forma de cada nota, el ajuste por
  altura y las correcciones.
- **Bow Emph. (CC17 en la toma):** encendido en los cambios de arco de la parte lenta (notas 4, 8, 10, 13 y 16), con la
  llegada corregida.
- **Velocity:** sigue la dinámica (y la métrica en lo lento) dentro de la zona de cada transición.

| | v7 C | v8 |
|---|---|---|
| Vibrato, mediana en lo lento (REF 8,0 c) | 11,5 c | 8,7 c |
| Notas lentas con el vibrato a ±5 c | 11 de 16 | 15 de 16 |
| Error de vibrato por nota, mediana | — | 0,4 c |
| Hueco de unión en lo lento, mediana / peor 10 % | −4,5 / −6,7 | −4,5 / −6,2 |
| Peor hueco del pasaje | −12,2 dB | −9,2 dB |
| Forma de nota (r), lento / corcheas | 0,87 / 0,73 | 0,85 / 0,79 |
| Afinación, error rms | 0,3 c | 0,5 c |

Sigue abierto:
- La caída al final de las notas lentas es −4,3 dB frente a −6,3 en la REF.
- El vibrato varía menos dentro de la nota (cv 0,29 frente a 0,47).
- El brillo: las muestras sin vibrato no son más oscuras en todas las alturas (en Si4 son más brillantes).

## Sexta vuelta: Expression a tope y la dinámica en Dynamics (26 nov)

El usuario pidió: «Expression, déjalo a tope todo el rato porque es el volumen… usaremos Dynamics. Y el vibrato
debería ir más o menos junto a la dinámica». Bow Emph. se deja como en v8. En el vídeo de Spitfire
(<https://www.youtube.com/watch?v=s0Gacn4k5LQ>) el presentador tiene Expression al 100 % todo el rato, y Spitfire
presenta Dynamics como «muy suave en el rango dinámico y en el de timbre». Bow Emph. es el pequeño golpe de un cambio de
arco escondido o de una nota enfatizada, y según el vídeo «se añade más moviendo el slider». lab8d lo midió como
conmutador.

**Comprobación tras reiniciar REAPER:** el render de la v8 ya no cancela con el de antes del reinicio (−11 dB), pero mide
igual: nivel 2,83 frente a 2,81, afinación 45/45. Dentro de una misma sesión dos renders cancelan a −60 dB, salvo unas
notas entre 29,0 y 30,7 s. Se comparan versiones solo con renders de la misma sesión.

### Laboratorio lab9 (`scripts/emulation/v9/lab9.py`, toma lab9 de ATK PERF)

Notas largas sin vibrato. Cada segmento baja un control y lo vuelve a subir, en escalón o en rampa de 0,3 s. Los
saltos de CC11 tienen los mismos dB que los de CC1.

| | CC11 (Expression) | CC1 (Dynamics) |
|---|---|---|
| Respuesta a un escalón | 2–3 ms | 50 % a 80–130 ms, 90 % a 180–480 ms |
| Cantidad (CC1 30 ≈ CC11 26) | −11,6 dB | −11,4 dB |
| Timbre a −11 dB | — | algo más de aire: +1…+3,6 dB en 4–16 kHz (cancelación −15 dB); a CC1 60, solo ganancia (−35 dB) |

El suavizado del CC1 encaja con un polo sobre el valor del CC: τ ≈ 0,13 s al bajar y 0,20 s al subir (error 1,6 dB).

### Toma v9 (`SSO SVN`, activa = v9e)

Se genera con `scripts/emulation/v9/build_pachelbel_v9.py` y `cycle_v9.sh`.
- **Expression:** CC11 a 127 toda la toma.
- **Dynamics:** el CC1 toca toda la curva de nivel en la capa suave, con techo 80. Se escribe adelantado con la inversa del
  modelo de lab9 (y + τ·dy/dt), que en simulación baja el error de 1,9 a 0,4 dB. El calentamiento se silencia con CC1 0.
- **Vibrato (pitch bend sobre muestras sin vibrato):** su profundidad sigue a la dinámica. Entre notas, 2 dB de vibrato
  por dB de nivel: en la parte lenta de la REF la relación es 2,2 (r 0,64). Dentro de la nota, 1 dB por dB. Las notas
  que la REF no vibra (casi todas cuerdas al aire, Re4 y La4) van sin vibrato. Escala 0,6.
- **Sin rellenos de unión:** eran golpes de la época CC11. Con el CC1 suavizado suben el final de la nota.

| | v8 (misma sesión) | v9e |
|---|---|---|
| Nivel por nota, error mediano lento / rápido | 0,5 / 0,5 dB | 0,3 / 0,9 dB |
| Vibrato mediano lento / rápido (REF 7,95 / 4,2) | 8,9 / 5,7 c | 8,7 / 6,8 c |
| Forma de nota r, lento / rápido | 0,87 / 0,77 | 0,48 / 0,77 |
| Caída al final, lento (REF −6,3) | −4,3 dB | −1,0 dB |
| Unión, mediana / p10 lento (REF −8,9) | −4,6 / −5,4 | −4,5 / −7,2 |

Por qué cae la forma en lo lento: las notas 3, 7, 9, 12 y 15 terminan en su punto más fuerte. Son las notas anteriores
a los cambios de arco con Bow Emph. (4, 8, 10, 13, 16), y llevan el golpe de +3,5…4,8 dB de Bow Emph. En la v8 ese
golpe lo tapaban las correcciones rápidas por CC11. Con Expression fijo y el CC1 suavizado, se oye tal como lo diseñó
Spitfire.

Trampa de las herramientas: `MEASURE_ONLY=1 cycle_v9.sh NOMBRE` sin `--prev` sobrescribe las correcciones acumuladas de
esa versión con solo el último ajuste. Así salió la v9c, sin las correcciones de la v8.

## Séptima vuelta: Dynamics con la envolvente de la REF (v10, 26 nov)

El usuario, sobre la v9: «Está mejor, desde luego. Sin embargo, creo que el movimiento de Dynamics no es natural ni
correcto. ¿Podemos asemejarlo a la envolvente de la referencia?». Y después: «las partes más fuertes de la referencia
corresponderán a la dinámica más fuerte que nos permita el plugin».

**Envolvente de la REF** (`scripts/emulation/v10/ref_envelope.py`): nivel cada 10 ms sobre los armónicos de las notas
que suenan; en cada unión suma la nota vieja y la nueva. `env_compare.py` mide el parecido con la REF (r de envolventes
suavizadas a 150 ms). Los niveles crudos por nota no sirven como nivel de frase: varían 16 dB contra 5 del objetivo
curado, por el acompañamiento. Por eso la v10 toma de la REF solo la forma dentro de cada nota.

**lab10** (capa fuerte, `lab10.py`): Re5 +1,2 dB a CC1 86 y +4,6 a 127 (sobre 84); Mi5 −3,6 y +0,4, y 2,5 dB más
brillante. Un cambio de capa en una ligada, puesto 0,15–0,30 s antes del note-on, da la nota nueva limpia (cancela a
−32/−35 dB con la de control), sin hundir la unión ni cortar la vieja. En el note-on o después, la unión cae 1–2 dB más.

**lab10b** (`lab10b.py`, tabla en `01 Pachelbel/meas/v10/cal_layers.json`): en la capa suave, CC1 60 = −2,6 dB en las
12 alturas. La capa fuerte es muy irregular: a CC1 86 va de −3,5 (Mi5) a +6,0 dB (Si4) sobre el 84, y a 127 de −0,5 a
+8,6. Las zonas de muestras están muy separadas: a CC1 84, Do#5 −39,9 dB y La5 −54,0.

**Toma v10** (`build_pachelbel_v10.py`, `cycle_v10.sh`, `v10_levelcorr.py`):
- **Dynamics:** el nivel de frase curado, ×2 para devolverle la amplitud original de la REF, más la forma dentro de cada
  nota de la envolvente real. La nota más fuerte va a CC1 127, y la curva se escribe 0,10 s adelantada.
- **Capas:** las frases a menos de 1 dB del máximo van a la capa fuerte (notas 5–10 y 34–37), el resto a la suave. El
  cambio se hace 0,2 s antes del note-on.
- **Compensación por altura:** 60 % de la zona de cada nota en su capa, más una corrección por nota contra el objetivo ×2.

| Envolvente frente a la REF (r) | v8 | v9 | v10a | v10b (activa) | v10c |
|---|---|---|---|---|---|
| Lento | 0,66 | 0,46 | 0,71 | 0,70 | 0,60 |
| Rápido | 0,60 | 0,57 | 0,75 | 0,72 | 0,64 |
| Error de nivel por nota (rms, objetivo ×2) | — | — | 3,2 dB | 2,65 dB | 2,1 dB |

Gráfica: `docs/img_v10_envolvente.svg`.

Límite abierto: con Expression fijo, las zonas desiguales del patch solo se pueden igualar moviendo Dynamics o
cambiando de capa.
- En la capa fuerte, el Do#5 no baja de +5,5 dB sobre la media. Las notas 7, 9 y 35 de la v10b quedan 6–9 dB altas.
- La v10c manda esas notas a la otra capa: iguala mejor los niveles, pero alterna timbres y pierde parecido con la REF.

## Octava vuelta: sin pitch bend, vibrato del patch (v11, 26 nov)

El usuario: «Me gustaría también desactivar el pitch. Y usar el vibrato normal, a ver qué tal». La toma v11 es la v10 con
el pitch bend a 0 toda la toma y el CC21 fijo en 100, el vibrato propio de las muestras. Se generó con
`build_pachelbel_v10.py --no-pb --vib-mode cc21 --cc21 100` y `cycle_v11.sh`, más dos vueltas de `v10_levelcorr.py`.
La toma activa es la v11b.

| | REF | v10b | v11b |
|---|---|---|---|
| Vibrato mediano, lento / rápido | 7,95 / 4,2 c | 7,9 / 7,7 c | 19,3 / 26,1 c |
| Afinación, error rms | — | 1,0 c | 12,1 c |
| Error de nivel por nota (rms, objetivo ×2) | — | 2,65 dB | 1,65 dB |
| Envolvente frente a la REF (r), lento / rápido | — | 0,70 / 0,72 | 0,61 / 0,55 |

Con las muestras con vibrato, los niveles por nota se igualan mejor: el Do#5 caliente no aparece. A cambio, el vibrato
mide 2,5 veces el de la REF en lo lento y 6 veces en lo rápido, y vuelve la afinación propia de las muestras.

## Novena vuelta: vibrato encajado nota a nota y Dynamics más suave (v12, 26 nov)

El usuario: «el control de dinámica debería ser algo más suavizado por lo general» y «el vibrato encájalo, no lo dejes
fijo». También señaló que la velocity depende de la duración y de los *runs*, según el manual.

**Manual de SSO v2** (feb. 2024, 72 págs.; no incluye las Solo Strings de 2025). En los Performance Legato (pág. 16):
- **Ataque tras silencio:** con velocity 1–9 sale un ataque suave; con 10–127, 3–4 capas de ataque spiccato/staccato con
  6 RR.
- **Transiciones lentas:** 1–19 portamento, 20–84 ligado de dedo, 85–127 cambio de arco.
- **Transiciones rápidas:** 1–84 dedo rápido, 85–127 lo mismo con un ligero acento.
- **Runs (muy rápido):** 1–84 escalas de dedo, 85–127 más acentuadas.
- **Elección del juego:** la velocidad de ejecución lo elige sola.

Dynamics «crossfades between the different dynamic layers» y Expression es «instrument trim». El vibrato (CC21) es un
fundido en las secciones. En el violín solo medimos un conmutador 64/65 (lab8).

En este violín el juego rápido solo entra por debajo de unos 0,2 s entre notas (`sso_opciones_ocultas.md`), y en
Pachelbel el mínimo es 0,44 s. Toda la pieza usa el juego lento.

**Toma v12** (`build_pachelbel_v10.py --vib-mode cc21fit`, `cycle_v12.sh`, una vuelta de `v10_levelcorr.py`):
- **Vibrato:** el CC21 va con vibrato en las notas que la REF vibra (10 c o más; 16 de 45) y sin él en las demás. Cambia
  3 ms antes del note-on, nunca dentro de la nota. El valor sigue la profundidad de la REF, aunque solo se oye de qué
  lado de 64 está.
- **Dynamics:** suavizado de 0,30 s en vez de 0,10; la línea recorre un 36 % menos.
- **Lo demás:** sin pitch bend, como la v11.

| | REF | v10b | v11b | v12b |
|---|---|---|---|---|
| Vibrato mediano, lento / rápido | 7,95 / 4,2 c | 7,9 / 7,7 | 19,3 / 26,1 | 8,2 / 5,3 |
| Afinación, error rms | — | 1,0 c | 12,1 c | 12,0 c |
| Error de nivel por nota (rms) | — | 2,65 dB | 1,65 dB | 1,55 dB |
| Envolvente frente a la REF (r), lento / rápido | — | 0,70 / 0,72 | 0,61 / 0,55 | 0,65 / 0,70 |

## Décima vuelta: Dynamics estable y vibrato continuo que nunca llega a cero (v13, 26 nov)

El usuario, sobre la v12: «Estabiliza mucho más el control de Dynamics. Hace el vibrato menos binario. Suaviza las
entradas y las salidas de vibrato. No reduzcas el vibrato hasta la nada del todo en casi ningún caso… Da la sensación de
que el control de dinámica vibra y eso no es lógico».

**Diagnóstico de la v12:**
- **Dynamics:** la línea oscilaba ±13 CC alrededor de la frase (desviación 6,5 CC), con 206 bajadas; 149 de ellas caían a
  menos de 0,2 s de un cambio de nota. Eran los baches de unión de la envolvente de la REF, que las muestras ya hacen
  solas, más los escalones de compensación por nota.
- **Vibrato:** el patch solo tiene dos muestras de nota mantenida, *molto vib* y *non-vib*
  (`sso_opciones_ocultas.md`), y ninguna opción de fundido. Con el CC21 el vibrato solo puede conmutar.

**Toma v13** (`build_pachelbel_v10.py --dyn-mode phrase --vib-mode pb --no-intonation`, `cycle_v13.sh`, una vuelta de
`v10_levelcorr.py`):
- **Dynamics:** una sola línea de frase, sin forma dentro de la nota ni baches. Los valores por nota (nivel ×2,
  correcciones y compensación por altura) se suavizan con 1,2 s. Las capas siguen eligiéndose por frase.
- **Vibrato:** con pitch bend sobre las muestras sin vibrato, sin mover la afinación. La profundidad sigue la frase y
  nunca baja de 0,35 veces la mediana en las notas que vibran; las cuerdas al aire quedan en 0,25 veces. Entra en
  0,35 s desde el 55 %, el bache en cada cambio de dedo es de solo un 25 %, y los cambios entre notas se suavizan con
  0,25 s.

| | REF | v12b | v13b |
|---|---|---|---|
| Oscilación de Dynamics alrededor de la frase (desviación / p95) | — | 6,5 / 12,9 CC | 3,2 / 6,6 CC |
| Vibrato mediano, lento / rápido | 7,95 / 4,2 c | 8,2 / 5,3 | 7,55 / 6,5 |
| Error de nivel por nota (rms) | — | 1,55 dB | 2,7 dB |
| Envolvente frente a la REF (r), lento / rápido | — | 0,65 / 0,70 | 0,58 / 0,65 |

Al suavizar la línea, la compensación por nota se reparte entre notas vecinas. Por eso vuelven las notas de zona
caliente o fría: Do#5 7, 9 y 35 entre +6 y +8 dB, y La5 38 a −8 dB.

## Undécima vuelta: desde cero, «tocado» (tomas P, 26 nov, tarde)

Tras leer los vídeos de Spitfire (`docs/spitfire-youtube-notas.md`) se abandonó el método de v4–v13, que copiaba
medidas de la REF a los controladores y corregía nota a nota con renders. Lo que enseña Spitfire es tocar el patch:
notas solapadas, la velocity elige la transición, la rueda de modulación sube y baja despacio con la frase, Expression
fijo. Generador nuevo y corto: `scripts/emulation/player/play_pachelbel.py`. De la REF solo toma las notas, su tiempo
y dónde hay cambio de arco. Sin correcciones por render.

| Toma | Pista | Qué hace |
|---|---|---|
| `P1 tocado` | `SSO SVN` | CC1: una línea lenta por frase más un pequeño swell en las notas largas, en una sola capa (≤ 82). CC11 a 127. Vibrato del patch todo el rato (CC21 100). Ligado de dedo en lo lento, cambio de arco donde la REF rearticula. Bow Emph. en las notas 4, 8, 10, 13 y 16 |
| `P2 vibrato tardio` | `SSO SVN` | Igual, pero las notas largas pisadas empiezan sin vibrato y lo encienden al 28 % de la nota; las cuerdas al aire, sin vibrato |
| `P1 tocado` | `SWAM VN` | El mismo plan en SWAM: CC11 = arco (línea de frase), CC1 = vibrato que sigue a la dinámica, entra tras el ataque desde el 45 % y nunca llega a cero; cuerdas al aire ×0,3 |

Medido una vez, sin iterar (`meas/player/`): las tres dan las 45 notas afinadas y a tiempo (llegada mediana −5…−30 ms).

| | Hueco de unión lento / rápido | Vibrato lento / rápido |
|---|---|---|
| REF | −4,6 / −3,4 dB | 7,9 / 4,2 c |
| SSO P1 | −4,6 / −3,4 | 15,9 / 25,4 |
| SSO P2 | −5,2 / −3,4 | 14,3 / 25,1 |
| SWAM P1 | −5,3 / −6,5 | 7,7 / 4,8 |

El vibrato grabado del violín SSO es dos a seis veces más ancho que el de este violinista y no se puede graduar. En
SWAM la regla «vibrato con la dinámica» cae sola en el ancho de la REF.

Hallazgos de paso:
- La «LLP» instalada (`Solo Violin legato NV-V BPD v1_1.nki`, carpeta `Instruments v2`) es la Spitfire Solo Strings
  antigua, las mismas grabaciones de 2010–11 que la actualización Solo Strings de SSO. Los vídeos de 2018–19 del §3 de
  las notas de YouTube (Virtuoso Violin, Total Performance) son de otra librería que no está instalada.
- En el proyecto, `SSO SVN` está en solo y las demás pistas en mute: un render de stem de una pista muteada sale en
  silencio. Hay que activarla para el render y devolverla a su estado.
- `SSO SVN` tiene Mic 1 al 100 % y Mic 2 al 57 %; no se tocó.

Nada de esto está escuchado todavía.

**Respuesta del usuario (26 nov, noche):** la LLP queda descartada. En P1/P2 el vibrato del patch, encendido en la
parte rápida, «queda muy exagerado», y preguntó si de verdad es binario y si se aprovechan velocities y parámetros.

- **Laboratorio repetido** (toma temporal «lab vib», Re5 mantenido, 12 valores de CC21): de 0 a 64 mide 2,8–3,1 c y
  de 65 a 127 mide 31 c al principio y 19,8 c después, idéntico dentro de cada lado. Una rampa dentro de la nota salta
  una vez. El patch instalado es el 1.3.4, el último que toca las Solo Strings. En este patch el control es un
  conmutador, aunque los vídeos lo enseñen como deslizador.
- **Toma `P3 vibrato continuo`** (`SSO SVN`, activa): `--vib pb --porta 35`. Muestras sin vibrato (CC21 30) y vibrato
  tocado con pitch bend: la profundidad sigue a la dinámica, menos en notas cortas, casi nada en cuerdas al aire;
  entra tras el ataque y la velocidad y el ancho varían un poco. Un portamento (velocity 12) en el salto Mi4→Do#5 de
  la nota 35. Medido: vibrato 6,7 / 5,7 c (REF 7,9 / 4,2), 45/45 notas, llegada −30 / 0 ms.
- **Sin usar todavía:** la capa fuerte de Dynamics (CC1 ≥ 86), Mute (CC16) y los re-ataques con hueco. La velocity
  dentro de una zona no cambia una nota ligada (lab8), así que solo decide el tipo de transición y los ataques.

**P4 (26 nov, noche).** El usuario rechazó el vibrato por pitch bend de P3 («no me gusta cómo queda») y pidió el del
patch con retardo, más progresivo y siguiendo la dinámica, velocities bien hechas, y alargar la pieza hasta donde
extendió la REF (79 s).

- **Toma `P4 vibrato progresivo`** (`SSO SVN`, activa, 0–79 s): `--upto 79 --vib ramp --bows ref --emph 8,16 --porta 35`.
  - **Vibrato (CC21):** cada nota pisada empieza con el control bajo (30–52) y sube en rampa hasta 72–115; cuanto más
    fuerte la frase, antes cruza el 65 (0,2–0,5 s tras sonar). Las notas cortas o suaves no llegan a cruzar; cuerdas
    al aire y trino, quietas. Solo baja en el note-on siguiente. Lo que se oye es el momento del cruce.
  - **Velocity = el arco:** arco nuevo 86–124 donde la REF rearticula (hueco ≤ −4,5 dB o pausa ≥ 0,03 s), ligadura
    24–82, portamento 12 en la nota 35, primera nota 8, entrada tras silencio 40. Dentro de la zona sigue la dinámica,
    el inicio de frase y la profundidad del cambio.
  - Bow Emph. solo en las notas 8 y 16.
- **Notas de 42–79 s:** `pachelbel_score_0_79.json`, `pachelbel_feat_score_0_79.json` y `pachelbel_targets_0_79.json`
  (134 notas; 89 nuevas, violín I hasta el Do#5 del compás 17; alineadas desde la partitura de Mutopia). El violinista
  añade un trino Re5/Mi5 a ~7 Hz en 42,1–43,3 s (10 notas marcadas `orn`). Los primeros 45 son idénticos a los `0_42`.
- **Medido una vez** (`meas/player/cmp_P4_79`, `micro4_79.json`):

| | 0–42 s lento / rápido | 42–79 s |
|---|---|---|
| Llegada mediana | −32 / 0 ms | 0 ms |
| Vibrato, P4 / REF | 14,8 / 7,9 c · 6,9 / 4,2 c | 7,5 / 6,9 c |
| Hueco de unión, P4 / REF | −5,4 / −4,6 · −2,4 / −3,4 dB | −3,4 / −3,7 dB |
| Notas afinadas | 45 de 45 | 79 de 89 |

- **El trino no sale:** con notas de 45–130 ms el ligado del patch (que tarda ~100 ms en dar el tono) se queda en Mi5 y
  cambia solo un par de veces. Son las 10 notas que fallan la afinación. Sin resolver.
- El CC1 de 42–79 s tiene suelo en 28 (por debajo el patch suena a aire); el nivel 0 dB sigue siendo el de 0–42 s, así
  que ese tramo no cambia al alargar.

**P5 (26 nov, noche).** El usuario, sobre P4: «como si el violín tuviera un ataque muy largo en todas las notas…
debería ser más como una letra D… no como una vocal que entra lentamente… parece un violinista que acaba de empezar».

- **Laboratorio** (`scripts/emulation/player/lab_attack.py`, 12 casos × 3 intervalos, CC1 70, sin vibrato). Tiempo de
  la nota nueva de −20 a −3 dB de su cuerpo, pico inicial, soplo de arco (5–14 kHz) y hueco previo:

| Unión | −20 → −3 dB | Pico inicial | Soplo de arco | Hueco antes |
|---|---|---|---|---|
| Ligado de dedo (vel 60) | 276 ms | −8,2 dB | +2,1 dB | −5,9 dB |
| Ligado de arco (vel 90 o 127) | 258 ms | −6,0 dB | +2,0 dB | −7,1 dB |
| Ligado de arco + Bow Emph. | 262 ms | −6,8 dB | +9,2 dB | −1,9 dB |
| Hueco 30 ms, vel 90 | 260 ms (sigue siendo ligado) | −7,3 dB | +2,0 dB | −7,4 dB |
| Hueco 60 ms, vel 30 / 45 | 134 / 130 ms | −4,4 / −3,2 dB | ≈ 0 | −8,2 / −8,8 dB |
| Hueco 60 ms, vel 60 / 75 | 100 / 92 ms | −1,7 / +0,4 dB | −0,3 / +1,3 dB | −7,3 dB |
| Hueco 60 ms, vel 90 | 86 ms | +2,2 dB | +3,1 dB | −6,9 dB |
| Hueco 60 ms, vel 120 | 78 ms | +3,6 dB | +7,2 dB | −6,5 dB |
| Hueco 100 ms, vel 90 | 76 ms | +2,3 dB | +3,3 dB | −12,6 dB |

  - Toda unión ligada, de dedo o de arco y con cualquier velocity, tarda unas tres veces más en llegar a la nota y no
    tiene pico inicial: es la «vocal». La zona 85–127 no da consonante.
  - Un ataque tras 60 ms de hueco habla en ~90 ms con soplo de arco, y su hueco es el mismo que el de un ligado. Con
    100 ms el hueco se dobla (el «le falta aire» de v5, que usaba 80 ms).
  - En el ataque, la velocity es la dureza de la consonante; por debajo de ~70 vuelve a ser lento.
- **Toma `P5 ataques`** (`SSO SVN`, activa, 0–79 s): P4 con `--attack --emph ""`. Cada arco nuevo (70 de 134 notas) es un
  ataque real: la nota anterior acaba 60 ms antes, velocity 76–112 según dinámica, inicio de frase y fuerza del cambio
  (mínimo 88 en Fa#4, Sol4 y Si4), note-on 5 ms antes. Las ligaduras (62) siguen ligadas. Sin Bow Emph. (no actúa en
  ataques).
- **Medido** (`meas/player/cmp_P5.txt`): soplo de arco al inicio, lento / rápido / 42–79 s: P4 −3,6 / −1,8 / −0,9 dB,
  P5 −1,8 / +2,7 / +1,9, REF +2,2 / +1,1 / +2,3. Hueco de unión ~1 dB más hondo que la REF. Llegada mediana −8 / 0 / 0 ms.
- El trino sigue sin resolver.

**P6 (26 nov, noche).** El usuario rechazó P5: «Tiene que ser ligado. Los arcos tienen que respetarse. Ahora suena
demasiado exagerado», y preguntó por qué las demos suenan bien y nosotros no.

- **Laboratorio del ligado** (`lab_attack.py … matrix`: dedo vel 60 / arco vel 100 × vibrato off / on × CC1 55, 80,
  100, 120; 3 intervalos):

| Ligado hacia… | −20 → −3 dB | Pico inicial | Hueco antes | Bajón a 120–250 ms |
|---|---|---|---|---|
| muestras sin vibrato, CC1 55–80 | 258–282 ms | −6…−8 dB | −6…−7 dB | −6…−7,6 dB |
| muestras sin vibrato, CC1 100–120 | 166–226 ms | −3,5…−5,5 | −6…−8,5 | −5…−9 |
| muestras con vibrato, CC1 55–80 | 132–148 ms | −3…−6 | −5…−8 | −1,4…−3,4 |
| muestras con vibrato, CC1 100–120 (capa fuerte) | inmediato | +1,9 dB | −0,7…−2,7 | −2,5…+0,5 |

  Las transiciones de ligado se grabaron fuerte y con vibrato: encajan con las muestras con vibrato y con la capa
  fuerte. Hacia las muestras sin vibrato y en dinámica baja, el patch funde la transición con un sostenido que no se le
  parece, y la nota entra como una vocal lenta. **Eso es lo que hacían v8–v13 (todo sin vibrato + pitch bend) y el
  arranque de cada nota en P2–P5.** Dedo y arco se comportan casi igual en todos los casos.
- **Toma `P6 ligado pleno`** (`SSO SVN`, activa, 0–79 s): `--vib on --dyn full --bows ref --emph "" --porta 35`. Todo
  ligado, arcos por zona de velocity como en P4, sin ataques con hueco. Vibrato del patch puesto en todas las notas
  (CC21 68–124, respira con la dinámica pero no baja de 65). Dynamics en las dos capas: frases a menos de 4 dB de la
  más fuerte en la capa fuerte (CC1 88–124), el resto en la suave (50–83); el cruce se hace 0,2 s antes de un note-on.
- **Medido:** las notas largas llegan a su cuerpo en 78 ms (P4: 160) y empiezan a −4,8 dB (P4: −9,1); medias 150 ms
  (178), cortas 148 ms (160). Soplo de arco +2,9 / +1,6 dB en rápido / 42–79 s (REF +1,1 / +2,3). 130 de 134 notas
  afinadas. A cambio, el vibrato mide 24 / 20 c (REF 6–8): en este patch, ligado que habla y vibrato contenido no se
  pueden tener a la vez.
- Sin probar: la mezcla de micros (ahora Close 100 % + Mic 2 57 %; el patch carga solo el Tree, que es con lo que se
  oyen las demos).

**P7 (26 nov, noche).** El usuario, sobre P6: «has mejorado bastante. Pero bastante, bastante». Pidió que las notas
vayan a tempo («esto está un poco descontrolado») y quitar «algún glissando que se te ha colado».

- **Toma `P7 a tempo`** (`SSO SVN`, activa, 0–79 s): P6 con `--tempo --porta ""`.
  - **A tempo:** de la REF solo se toma dónde cae cada negra, con el pulso suavizado (4 pasadas 1-2-1) para que derive
    por compases y no salte de pulso en pulso. Dentro del pulso, cada nota va donde la pone la partitura (negras desde
    el c. 3, corcheas desde el c. 7, luego el `qn` de `pachelbel_score_0_79.json`). Las notas se mueven 39 ms de mediana
    y hasta 231 ms respecto a la REF; las semicorcheas, que en la REF tenían una dispersión de 62 ms, quedan iguales.
    Rejilla resultante: `gen/player/P7_take_grid.json`.
  - **Glissandos:** fuera el portamento de la nota 35; ligaduras con velocity mínima 40; las ligaduras con salto de
    5 semitonos o más van en la zona de arco (90), que no desliza.
  - **Adelanto por tipo de unión**, uno solo por clase: arco 70 ms (85 en largas), ligadura de dedo 110 ms (120 en
    largas). La ligadura de dedo llega ~35 ms más tarde que el cambio de arco; la capa de Dynamics no influye.
- **Medida de llegada nueva:** `scripts/emulation/player/arrival.py` (cruce de la fundamental nueva sobre la anterior en
  cada unión). El «arr_err» de `metrics_vs_ref.py` no sirve fuera de los tiempos de la REF, y el detector de
  `onset_shape.py` satura. P7 frente a su rejilla: mediana +3 ms, p10 −21, p90 +67; todas las clases entre −1 y +15 de
  mediana. Quedan ~6 uniones 120–200 ms tardías según la medida (notas 21, 33, 61, 69, 79, 82), varias hacia Re4 al
  aire o en salto de octava, donde la medida es dudosa. Sin corregir nota a nota.

**P8 (26 nov, noche).** El usuario, sobre P7: «mucho mejor». Pidió relajar la dinámica «solo un poquito» («me suena con
mucha fuerza») y hacer bien el trino.

- **Laboratorio del trino** (`scripts/emulation/player/lab_trill.py`, Re5/Mi5, 12 formas): el ligado del patch sí
  alterna limpio si las notas son iguales, de ~70 ms, y van separadas por un hueco de 5 ms en vez de solapadas
  (16 cambios de 16, 197 c entre las dos notas, cada nota 60 ms). Con solape, o con las duraciones desiguales de la REF
  (42–132 ms), se queda pegado en una nota. Por pitch bend sobre Mib5 el salto se queda en 145–155 c: desafinado.
- **Toma `P8 trino`** (`SSO SVN`, activa, 0–79 s): P7 con `--ease` y el trino reescrito.
  - **Trino (42,2–43,2 s):** el Re5 escrito suena 0,2 s, luego Mi-Re-Mi-Re-Mi-Re-Mi a 72 ms por nota con hueco de 5 ms,
    velocity 60, y el Re5 reposa 0,31 s antes del Do#5. Son 7 notas cortas en vez de las 9 de la REF, porque a tempo el
    hueco es más corto. En el render salen los 4 Mi alternando (antes, 2–3 irregulares).
  - **Dynamics:** solo las frases a menos de 2,5 dB de la más fuerte usan la capa fuerte (antes 4 dB), y su techo baja
    de 124 a 110. Nivel medio −1,7 dB respecto a P7 y algo menos de brillo (−0,5 dB de agudos).
  - Una nota repetida ya no solapa con la anterior (Re5→Re5 en 42,2 s): su note-off cortaba la nueva.

## Pendiente / ideas
- Barber compases 44–56 (el clímax) no se transcribieron.
- SWAM en secciones: calibrado (`instruments_swam_sections.json`, ligado mucho más rápido: 30–90 ms) pero sin
  emular aún.
- Afinación expresiva por pitch bend: solo probada en SWAM violín.

### P9 «notas largas» (27 nov)

Tras validar P8 («el sonido ya es limpio») el usuario pide más expresividad. Un solo cambio: en cada nota larga
(≥ 0,9 s) el Dynamics dibuja un arco por arco de violín (`--shape`: abre hasta poco antes de la mitad y suelta hacia
el cambio de arco), el doble de hondo que en P8. Notas, velocities, tempo y trino idénticos a P8.

- Medido: la nota empieza ~1 dB más abajo respecto a su centro y acaba ~0,5 dB más abajo; nivel total igual
  (−39,8 frente a −39,9 dB); llegadas sin cambio (mediana +3…+7 ms).
- Límite encontrado: dentro de una capa el Dynamics mueve poco. Capa fuerte: 88→116 son solo ~1,2 dB. Capa suave:
  50→83 son ~4 dB. El salto grande está entre capas y no se puede cruzar con la nota sonando. Con Expression fija a
  127, la forma dentro de la nota no puede pasar de ~1–1,5 dB en las frases fuertes.
- Descartado sin escuchar: abrir más la línea de frase (×2,4). Con las dos capas ya ocupadas daba casi los mismos
  valores que P8.

### P10 «expression» (27 nov)

El usuario acepta probar Expression solo para la forma de las notas largas (pregunta si no sería mejor Dynamics:
dentro de una capa Dynamics también es solo ganancia y no tiene recorrido). `--expr 2.5`: arco de CC11 por nota
larga (127 en el 42 % de la nota, 91 en las uniones entre dos largas, 40 % de hondo junto a notas cortas), sobre P9.

- Medido: el arco suma ~2,4 dB a P9 en el principio y en el final de cada nota larga; nivel total −0,5 dB;
  llegadas sin cambio.
- Riesgo a escuchar: los principios de nota quedan 3–7 dB bajo el centro a los 160 ms; puede recordar a la «vocal».
