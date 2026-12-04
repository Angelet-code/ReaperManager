# EL ATLAS DE LA ÚLTIMA LUZ
## 05 — Revisión cruzada integrada y veredicto previo a MIDI

**Alcance.** Nueva revisión de `00-direccion.md`, `01-armonia.json`, `02-melodias.json` y `03-orquestacion.md` después de integrar `04-revision-previa.md`. Se verificaron individualmente B01–B17, I01–I18 y M01–M04; todas las guías armónicas; las transposiciones y los roles de los `placements`; las 194 notas de guitarra; las nuevas reducciones de TPT; las técnicas simultáneas; las respiraciones y los silencios estructurales.

**Método y límite.** Validación estática y cálculo de tiempos a partir de las notas, duraciones, asignaciones y tempos escritos. No se ejecutó REAPER, no se escribió MIDI, no se modificaron las cuatro fuentes y no se afirma haber escuchado el resultado. La revisión busca tanto restos de los hallazgos anteriores como conflictos introducidos por las correcciones.

# 1. Veredicto y cifras

**No queda ningún bloqueante objetivo. MIDI queda AUTORIZADO para comenzar la programación, no para dar por validado o terminado el mockup.**

La armonía está unificada, todas las alturas realizadas en `02` entran en el rango práctico de su asignación corregida, la guitarra es físicamente realizable en lo escrito, las incompatibilidades de hosts anteriores están eliminadas y no aparecen nuevos choques armónicos bloqueantes. R01–R03 son **correcciones obligatorias de realización** que deben incorporarse en la primera pasada y verificarse antes del render; no exigen rediseñar la arquitectura. La escucha humana y las pruebas de biblioteca siguen siendo imprescindibles para cualquier entrega.

| Severidad | Hallazgos | Alcance |
|---|---:|---|
| **BLOQUEANTE** | **0** | Ninguna nota imposible, choque armónico no resuelto, técnica simultánea incompatible o estructura métrica rota. |
| **IMPORTANTE** | **3** | R01: duplicación literal; R02: cinco pasajes nuevos sin aire suficiente; R03: tres tramos previos que aún superan el aire previsto. |
| **MENOR** | **2** | R04: diez etiquetas de registro; R05: redacción de la entrada de M2 en V. |
| **Total** | **5** | Los hallazgos agrupados detallan abajo todos los compases afectados. |

**Resultado sobre el informe anterior:** B01–B17 están corregidos en su causa original. I01–I18 están incorporados; I13 deja una limitación tímbrica explícita para escucha, no un falso solo. M01–M03 están corregidos. M04 queda parcialmente corregido y se amplía en R04 al recalcular los extremos reales de todos los bloques.

# 2. Hallazgos restantes

## R01 — IMPORTANTE — II 45–46 — duplicación literal GTR + VC introducida por el reparto corregido

- **Causa objetiva:** dos layers de `II_B_paisaje` realizan exactamente la misma frase, en los mismos compases, con transposición 0 y los mismos onsets: una asignada a **GTR L** y otra a **VC Long**. No es una contramelodía: es la misma línea al unísono. La etiqueta VC 59–67 además no cubre el G3 = 55 real de 46. Esta duplicación puede cubrir el ataque de guitarra y no tiene una función de color justificada.
- **Corrección específica:** eliminar la layer melódica de **VC en 45–46**. GTR conserva la respuesta y el arpegio; VC entra con su línea en **47–48, −12**, mientras V2/VA y CB/BSN mantienen armonía y bajo. Actualizar `00/03` a «VC Long 47–48» y borrar la layer redundante de `02`. Si se prefiere conservar VC en 45–46, hace falta escribir una línea independiente distinta y someter su balance a escucha; no basta con cambiar CC1.

## R02 — IMPORTANTE — cinco pasajes nuevos sin aire real suficiente

Las alturas y los roles nuevos son viables, pero las duraciones escritas producen tramos continuos que contradicen el plan de aire. No son limitaciones que deban ocultarse ni simples observaciones subjetivas: los tiempos se derivan directamente de `02`.

| Movimiento / pista | Compases y causa medida | Corrección específica |
|---|---|---|
| **II — TPT reducción** | **81–88:** 14,55 s sin silencio a negra = 132; la articulación de 84 tiene duración cero y no proporciona aire. | Sustituir **A4 de 85, beats 0–2**, por **silencio de 2 qn**. Conservar D5 en beats 2–4 y toda la llegada de 84. Resultado: 0,91 s de aire en 85; ningún tramo supera cuatro compases. |
| **IV — FL a2 en M1 aumentado** | **77–82:** la asignación compartida V1+FL produce **10,67 s** continuos desde la anacrusa de 77 hasta 82; los marcadores de 78/80 no son aire para FL. | V1 mantiene M1 +12 en 77–82. Dividir la asignación de **FL a2 en 77–79 y 81–82**, dejando **80 completo en reposo para FL**. V1 cubre 80; no cambia ninguna altura base ni la llegada. |
| **V — TPT reducción 49–56** | **49–56, beat 2:** 18,60 s antes del primer silencio real; el reposo final de 56 no corrige la acumulación anterior. | Cambiar **A4 de 52, beat 0**, por silencio de **1 qn**, y **G4 de 54, beat 0**, por otro silencio de **1 qn**. Conservar el resto de onsets y el silencio final de 56. Cada hueco dura 0,60 s a negra = 100. |
| **V — TPT reducción 57–64** | **57–64:** 19,20 s sin reposo; el marcador de 60 es solo articulación. | Cambiar **A4 de 60, beat 0**, por silencio de **1 qn** y convertir **61 completo** en silencio de **4 qn** —suprimir G4–B4–D5 solo en la reducción TPT—. La subdominante queda cubierta por el tutti; TPT vuelve en 62 y sostiene D5 en 63–64. |
| **V — TPT reducción 73–80** | **73–78:** 14,40 s antes del reposo de 79; el handoff de 76 no es aire. | Cambiar **B4 de 76, beat 0**, por silencio de **1 qn**. Conservar D5–F♯5–B4 posteriores, el reposo completo de 79 y D5 de 80. El tramo 73–75 dura 7,20 s y la pausa nueva dura 0,60 s. |

Estas modificaciones no alteran las líneas principales de V1/FL ni las cadencias. Deben quedar reflejadas como silencios y `breaths` reales, no como `articulation` de duración cero.

## R03 — IMPORTANTE — tres tramos previos que todavía exceden el aire previsto

No fueron creados por las nuevas armonías, pero aparecen al medir las asignaciones completas y deben corregirse en la misma pasada.

| Movimiento / pista | Compases y causa medida | Corrección específica |
|---|---|---|
| **I — OB a2** | **17–20:** 9,29 s desde la anacrusa de 17 hasta el final de 20 a negra = 84, sin pausa interna; el handoff posterior no reduce esa duración. | En 18, dividir **C5 del beat 3**, actualmente 1 qn, en **C5 0,5 + silencio 0,5** en beat 3,5. Produce 0,36 s de aire antes de 19, conserva la resolución D5→C5 y no toca la blanca cadencial de 24. Registrarlo como `breath` de OB. |
| **III — CL a2** | **33–36:** 10,00 s desde la entrada de 33 hasta el final de 36, sin el relevo cada dos compases exigido por `03`. | En 34, dividir **F4 del beat 2** en **F4 0,5 + silencio 0,5** en beat 2,5. Produce 0,50 s de aire, conserva las alturas y los onsets de la respuesta y no altera A7b9 de 35–36. Registrarlo como `breath` de CL. |
| **V — FL/OB en la coda final** | **73–76:** 9,60 s antes del silencio de 77; los handoffs de 76/78 no descansan a las maderas que siguen la línea. | V1 conserva toda la melodía. Asignar **FL/OB 73–75**, dejar **76 completo en reposo para esas maderas** y reanudarlas en 77 según el plan. Así la respiración ocurre después de 75 sin cortar V1 ni la llegada interna. |

## R04 — MENOR — diez etiquetas de registro que no describen el resultado sonante

- **Causa:** las transposiciones están bien aplicadas a las notas, pero varios campos `register` y sus repeticiones en `00/03` tienen extremos incorrectos. El generador debe usar `notes + transposition`, nunca reconstruir alturas desde estos textos. Ninguna altura real queda fuera del rango práctico del instrumento.
- **Corrección específica:** actualizar las etiquetas como sigue; si R01 elimina VC 45–46, esa etiqueta se borra en vez de corregirse.

| Movimiento / layer | Texto actual incorrecto | Resultado real y corrección |
|---|---|---|
| **II A′ 25–28, V1 −12** | `F#4–E5 (66–76)` | **D4–E5 = 62–76**; D5 de 25 se convierte en D4. |
| **II A″ 73–76, V1 −12** | `66–76` | **62–76**. |
| **II A″ 77–80, V1 base** | `71–86` | **69–86**; A4 de 80 queda por debajo del mínimo anterior. |
| **II B 45–46, GTR** | `B3–G4` | **G3–G4 = 55–67**; G3 aparece al final de 46. |
| **II B 45–46, VC** | `59–67` | Si se conserva otra realización, la base es **55–67**; si se aplica R01, eliminar la layer. |
| **IV arpegio 21–28** | `A3–G4` | **G3–G4 = 55–67**; G3 aparece en 22/23. |
| **IV desarrollo 41–44, VC −12** | `F3–F4 (53–65)` | **F3–G4 = 53–67**; G5 de 43 se convierte en G4. |
| **IV superposición 65–68, HN −12** | `G3–G4 (55–67)` | **A3–A4 = 57–69**; F♯4 final = 66 sigue siendo correcto. |
| **V introducción 1–6, FL** | `67–83` | **66–83**; F♯4 = 66 de 2 es el mínimo real. M04 no había corregido ese extremo. |
| **V clímax 59–60, HN −12** | `61–67` | **57–67**; A4 de 60 se convierte en A3 = 57. |

## R05 — MENOR — V 1–8 — la redacción niega una entrada de M2 que sí existe

- **Causa:** `00` dice «M2 responde solo al final» y `03` dice que HN 7–8 no lo anticipa, pero FL SOLO realiza ya el M2 completo de **5** dentro de su layer 1–6. HN presenta después el fragmento de 7–8. Las notas son coherentes; la descripción formal no lo es.
- **Corrección específica:** escribir en `00`: **«M2 responde en 5 y vuelve fragmentado en 7–8»**. En `03`, precisar: **«FL ya ha presentado M2 en 5; HN entra con su propia respuesta en 7–8»**. No cambiar notas, transposiciones ni la asignación FL/HN.

# 3. Verificación individual de B01–B17

| ID | Estado | Comprobación actual |
|---|---|---|
| **B01** | Resuelto | I 30–32 = C–D7–G en `00/01/02`; C5 ya no choca con Bm y D7–G se confirma en 28–29 y 31–32. |
| **B02** | Resuelto | II 17–24 usa D–G–C–A7–G–Em7/G–D/A–A7; F5 natural de 19 baja a E5 y V1 cubre 19–20. |
| **B03** | Resuelto | II 29–32 = C11–Cadd9–C/G–C. `C11` en la gramática de `pitch.js` contiene C–E–G–F, sin Bb ni D; coincide con el Cadd11 solicitado. No aparece C♯ en 32. |
| **B04** | Resuelto | II 33–36 = D–G–D/F♯–A7; C6→B5 realiza 4–3 en 34 y F♯5 vuelve a ser tercera en 35. |
| **B05** | Resuelto | II 43 C, 44 D7, 46 C, 51 C, 52 A7, 53 D; F♯7–Bm queda solo en 47–48. La ♭9 incorrecta de 52 desaparece. |
| **B06** | Resuelto | II 57–60 = D–Bm9/D–Dmaj9–D, con D en el bajo; todas las notas de 58–59 pertenecen al acorde declarado. |
| **B07** | Resuelto | II 65–68 = C/Gm, C/Gm, Gm/A7, A7/A7; los ataques siguen en pulsos 1 y 3 y el pedal continúa en 69. |
| **B08** | Resuelto | III 31 = A4–E5–D5 con silencio final; conserva quinta y segunda y no introduce C♯/B contra D7. |
| **B09** | Resuelto | III 57–58 Gm9, 59–60 Eb/D, 61–62 Asus4, 63–64 A7b9; guía y plan son idénticos y el enlace a IV 1 queda intacto. |
| **B10** | Resuelto | La base de IV 47 es D5–A5–G5; CL −12 produce D4–A4–G4. No queda Ab y la célula conserva quinta, segunda y silencio. |
| **B11** | Resuelto | Existen **144 notas nuevas de arpegio**: I 32, II 64, IV 48. Con las 50 notas melódicas actuales suman las **194 de guitarra**. V 65–68 no recibe arpegio. |
| **B12** | Resuelto en rango; nuevo fraseo en R02 | HN no recibe el registro de II 19–20; VC 47–48 −12; HN 53–56 −12; V1 dirige 81–88 y TPT tiene notas propias 67–79. |
| **B13** | Resuelto | III 45–47 HN −12 = 57–69; M3 permanece en 73–76 y los planos quedan separados. |
| **B14** | Resuelto en rango; R02/R04 | IV usa bloques completos: VC/CL/HN −12, M1 +12, M2 HN −12 y TPT reducción 67–76. Ninguna altura resultante es imposible. |
| **B15** | Resuelto en rango; R02/R04 | V aplica HN −12/−24 por bloques, D6 solo V1/FL, TPT con notas propias y reposo 79; HN final termina en D4. |
| **B16** | Resuelto | I 45–48: solo VA Spiccato; VC Long CS + CB Long. No hay Long+Spiccato en VC. |
| **B17** | Resuelto | II 89–96: VC es Long CS en toda su intervención, incluido bajo/divisi; CB/BSN usan Long en otro host. |

# 4. Verificación individual de I01–I18 y M01–M04

| ID | Estado | Comprobación actual |
|---|---|---|
| **I01** | Resuelto | I 18 contiene D5 1 qn→C5 1 qn; la novena resuelve antes de B4 y la blanca total no se acorta. R03 añade aire interno sin cambiar esa conducción. |
| **I02** | Resuelto | I 21 = Emadd9/D en plan y guía; bajo D y conducción documentados. |
| **I03** | Resuelto | I 37–42 alterna C/D–G/D exactamente en los cuatro documentos. |
| **I04** | Resuelto | II 76 A7; III 9 F6; III 41 Ebmaj7add9; V 22 Em7/G; V 23 D/A; V 37 Emadd9/D; V 52 A7. |
| **I05** | Resuelto | III 49–52 mantiene D/A en VC/CB; F queda solo en la melodía y F4→E4 conduce al add9 de 53. |
| **I06** | Resuelto | III 26 Ebmaj7 y 34/42 Bbmaj7/D; las resoluciones D→C y A→G están escritas. |
| **I07** | Resuelto | IV 62 = G7 de color; F–B queda explicado como 7→3 y cuarta aumentada doria. IV 63 contiene F5 1 qn→E5 0,5 antes de G5 y conserva 3 qn sin solapes. |
| **I08** | Resuelto en arquitectura; escucha pendiente | IV 68 fija F♯4 sonante en HN y D major de 69 exige F♯ estructural; `00/01/03` ordenan rearticularlo/sostenerlo en V1/maderas. Su prominencia perceptiva se comprobará con audio. |
| **I09** | Resuelto | V 68 contiene B3 0,5→A3 0,5, con digitación válida y objetivo A3 = 57. |
| **I10** | Resuelto | II 1–4 son silencio de HN; HN 5–8 −12 = 50–64. |
| **I11** | Resuelto | II 69–72 asigna toda la línea y el tresillo a V1; C♯6 = 85 entra en su rango y HN queda en notas interiores. |
| **I12** | Resuelto | II 89 usa VA; III 61–64 queda en OB 67–79 y VC solo bajo; IV 9–12 HN −12 = 50–62; E6 de IV 76 solo V1/FL. |
| **I13** | Texto corregido; limitación de escucha | Ninguna línea VC/HN a6 se presenta ya como solo. La intimidad de III 1–8, II 95–96 y IV 9–12 debe evaluarse con el timbre real de sección. |
| **I14** | Resuelto | III 33–36 = CL a2, con notas reales 57–70 dentro de la zona documentada 50–70; no se presupone Bass Clarinet. |
| **I15** | Resuelto | III 23 M1 = V1; IV 17–20 = V1+CL; IV 21–36 mantiene V1 continuo y OB/CL en respuestas. |
| **I16** | Resuelto en notas; etiquetas en R04 | II 25–28/73–76 y V 11–12/20 usan −12 por bloques; los picos posteriores recuperan registro antes de los clímaxes. |
| **I17** | Resuelto en escritura; aire FL en R02 | IV 77–82: M1 +12 = 81–88; M2 HN −12 = 55–74; TPT = 67–76; M1 queda por encima y D6 cierra en V1/FL. |
| **I18** | Resuelto | III 9–16 está etiquetado como M1 diatónico en F en mapa, sección, frase y orquestación. |
| **M01** | Resuelto | Los **65 marcadores cero** son exclusivamente `articulation`, `handoff` o `exit`. Las **101 marcas positivas** tienen silencio real; I 13–14 se apoya en la asignación de CL, no en un silencio monofónico ficticio. III 48 e IV 83 son metadatos de sección. |
| **M02** | Resuelto | V 14→54 se describe como transformación; V 34 contiene C5→E5 sin B4 y V 38 conserva la 4–3 real. |
| **M03** | Resuelto | SYN entra en I 33 sobre G y E aparece en 34; IV 90→V 1 D5 y V 2 D major están redactados igual en los cuatro documentos. |
| **M04** | Parcial; ampliado en R04 | Las zonas máximas originales están corregidas, pero el cálculo completo ha detectado extremos adicionales, incluido F♯4 de V 2. |

# 5. Validación cuantitativa y nuevos choques

## Datos y armonía

- **60 frases/partes escritas, 1.504 notas y 172 silencios.** Los 386 compases conservan sus duraciones y la duración total de **14:58,5**.
- **Todos los `harmonyGuide` coinciden literalmente con `01-armonia`: 0 diferencias.** Las celdas de dos acordes conservan el orden y los puntos de división.
- Los 386 símbolos de `01` se analizan con la gramática de `pitch.js` sin errores. Las transposiciones de octava no cambian clase de altura y no introducen choques modales.
- Las correcciones B01–B10 eliminan los choques anteriores. Las disonancias restantes son las ya aceptadas como vecinas, pasos, suspensiones, extensiones o recontextualizaciones.
- En la única altura nueva que no pertenece literalmente al acorde de su ataque, **A4 de TPT en IV 81, beat 1 sobre G**, se trata de una novena breve en la última corchea del primer pulso que anticipa el A7 del segundo pulso; no es un bloqueante ni una nota fuera de Re mayor. Debe escucharse su claridad dentro del tutti, no corregirse automáticamente.

## Guitarra: 194/194 comprobadas

- **50 notas melódicas + 144 de arpegio = 194.** Desglose nuevo: I 32, II 64, IV 48.
- **0 errores** de `afinación + traste = MIDI`, cuerda, posición, dedo izquierdo, dedo derecho, rango 40–84 o resonancia booleana.
- **0 solapes en la misma cuerda**, 0 resonancias prolongadas desde una nota `resonate:false`, 0 duraciones que crucen una barra y 0 conflictos entre un dedo ocupado y otra digitación incompatible.
- Los arpegios usan notas del acorde vigente. En II 47, MIDI 58 realiza correctamente la sensible A♯ de F♯7 aunque el nombre genérico pueda mostrar Bb.
- En II 45–46 hay **0 colisiones de cuerda** entre melodía y arpegio: el apoyo deja libre la cuerda de cada nota melódica durante toda su duración.
- Las digitaciones con cejilla parcial y los desplazamientos mediante cuerdas al aire son físicamente viables. El pulgar en una cuerda aguda puntual no es imposible ni se ha penalizado como regla genérica.

## Rangos, roles, técnicas y silencios

- Todas las alturas resultantes de `placements` están dentro del rango práctico de la asignación corregida: V1/FL hasta 88, OB hasta 79, CL hasta 76 en la realización actual, VC hasta 76, HN hasta 74, TPT hasta 79 y GTR hasta 72. R04 es documental, no una excepción de rango.
- No quedan referencias de `phrase` rotas ni transposiciones parciales. La única realización idéntica no justificada es R01.
- No hay Long+Spiccato, Long+Long CS ni Tremolo+Marcato simultáneos en un mismo host en la realización escrita. Los cambios entre secciones conservan la regla de note-off antes de keyswitch.
- **I 48:** último medio pulso vacío; **II 72:** última corchea vacía; **III 48:** las dos capas melódicas carecen de notas en todo el compás y la salida está en metadatos de sección. **IV 83–84:** retirada de HN registrada como `sectionExit`, no como respiración de una frase terminada.
- Las respiraciones positivas restantes tienen respaldo material o de asignación. R02/R03 corrigen los tramos que aún exceden el plan de aire sin tocar los silencios estructurales.

# 6. Limitaciones que requieren escucha o pruebas, no corrección compositiva automática

## Escucha humana obligatoria

1. **Timbre de sección:** una línea de VC Long CS en III 1–8 y HN a6 en II 95–96/IV 9–12 puede o no producir la intimidad buscada; ya no se falsifica un solo en los documentos.
2. **Registros graves en tutti:** especialmente HN −24 en V 51–52 y las líneas HN −12 en II/IV/V. Están dentro de rango, pero su audibilidad y utilidad como refuerzo solo se juzgan con el balance real.
3. **Jerarquía y clímax:** comprobar que M1 domina sobre M2 en IV 77–82, que IV supera en agresividad a V y que V culmina por completitud, no solo por números de registro.
4. **Colores deliberados:** G7 de IV 62, la cuarta aumentada F–B, la 13.ª anticipatoria de IV 68 y la novena anticipada de IV 81 deben evaluarse en contexto sonoro.
5. **Balance y naturalidad:** melodía/contramelodía, cuerda frente a guitarra, respiración percibida, legato y continuidad emocional requieren stems y escucha humana.

## Pruebas técnicas posteriores, no confundir con escucha

- Cargar los patches disponibles y descartar estados Kontakt vacíos; confirmar keyswitches reales y la articulación iluminada.
- Calibrar CC1/CC11/CC21, velocity, legato, compensaciones de latencia y String Force por la versión instalada. La disponibilidad documental no demuestra esas mediciones.
- **No fijar alturas definitivas de TIMP hasta comprobar tecla→altura.** Es una prueba técnica concreta del host, no una limitación que pueda resolverse solo escuchando el master.
- Renderizar por secciones y revisar stems antes de cualquier master. Estas tareas pertenecen a la producción y no invalidan la autorización para comenzar la escritura MIDI corregida.

# 7. Condición de autorización

**Autorizado iniciar MIDI con las versiones integradas como base, aplicando R01–R03 como correcciones obligatorias de realización y saneando R04–R05.** No se autoriza afirmar que el mockup está terminado ni que la calidad musical queda demostrada hasta que:

1. R01–R03 estén incorporadas y se repita la comprobación de duraciones y aire.
2. Las alturas resultantes sigan coincidiendo con las etiquetas corregidas de R04.
3. Las pruebas técnicas de cada host hayan pasado y los silencios estructurales sigan intactos.
4. Se complete la escucha humana por secciones, incluidos clímaxes, líneas de sección, guitarra y enlaces entre movimientos.
