# EL ATLAS DE LA ÚLTIMA LUZ
## 06 — Revisión de la primera pasada MIDI

**Veredicto: NO APLICAR el `build.json` ni los `replace_midi` actuales.** `PASS_STATIC` no representa suficientemente esta salida. Hay cuatro bloqueantes que exigen corregir el generador, regenerar y repetir la revisión antes de cargar el proyecto.

**Alcance y límite.** Se revisaron `out/midi.json`, `validation.json`, `score-summary.json`, `placement-ledger.json`, `build.json`, el generador y los algoritmos de validación y escritura MIDI. Se contrastaron con `00-direccion.md`, `01-armonia.json`, `02-melodias.json`, `03-orquestacion.md` y `05-revision-integrada.md`. No se ejecutó REAPER, no se enviaron comandos, no se escuchó audio y no se modificaron partitura ni generador.

Los compases locales reinician en cada movimiento. Entre paréntesis, `G` indica compás global. Las alturas usan MIDI 60 = C4. Las duraciones de frase proceden de las notas interpretadas; los compases propuestos para corregir respiraciones se refieren al ataque nominal, no a su pequeña anticipación por humanización.

# 1. Resumen y decisión

| Severidad | Hallazgos | Efecto |
|---|---:|---|
| **BLOQUEANTE** | **4** | B01: duplicados y note-offs; B02: resoluciones superpuestas; B03: vientos sin aire; B04: conducción cadencial incumplida. |
| **IMPORTANTE** | **3** | I01: pedales sin reataque; I02: articulación inicial en el mismo tick; I03: cobertura insuficiente del validador. |
| **MENOR** | **2** | M01: falsos positivos de diagnóstico; M02: claridad de segundas graves reservada a escucha. |
| **Total** | **9** | Solo B01–B04 impiden por sí mismos aplicar ahora el build. |

**Decisión de flujo:** B01–B04 deben resolverse en código y en una nueva salida. I01 e I03 deben incorporarse a esa regeneración para no reintroducir errores. I02 es una puerta técnica de carga, no una cuestión de escucha. M01–M02 no justifican bloquear por sí solos.

# 2. Hallazgos BLOQUEANTES

## B01 — 16 duplicados nominales producen notas residuales y note-offs tardíos

**Compases y pistas.** Los 16 pares tienen idéntico ataque nominal, altura y canal. La humanización separa los onsets; el recorte posterior deja primero una nota de **0,04 qn** y después la nota principal, con un solape de **0,0135–0,0335 qn**. En un patch no diseñado para dos notas iguales simultáneas, el note-off de la residual puede cortar la nueva.

| Compás local (global) | Pista / altura | Funciones duplicadas | Solape |
|---|---|---|---:|
| I 7 (G6) | VA F3 | movimiento + fondo | 0,0293 qn |
| II 52 (G108) | OB C♯5 | dirección escrita + respuesta generada | 0,0157 qn |
| II 52 (G108) | HN F♯3 | fondo + dirección escrita | 0,0135 qn |
| II 53 (G109) | HN B3 | fondo + dirección escrita | 0,0243 qn |
| II 56 (G112) | V2 C♯4 | fondo + movimiento | 0,0275 qn |
| II 79 (G135) | BSN E3 | bajo + fondo | 0,0240 qn |
| II 87 (G143) | BSN A3 | bajo + fondo | 0,0191 qn |
| III 11 (G163) | VA D3 | movimiento + fondo | 0,0327 qn |
| III 26 (G178) | V2 G3 | movimiento + fondo | 0,0335 qn |
| III 41 (G193) | BSN E♭3 | bajo + fondo | 0,0326 qn |
| IV 2 (G218) | VA D3 | movimiento + fondo | 0,0266 qn |
| IV 38 (G254) | V2 C4 | movimiento + fondo | 0,0251 qn |
| IV 42 (G258) | V2 A3 | fondo + movimiento | 0,0309 qn |
| IV 57 (G273) | BSN E3 | fondo + bajo | 0,0312 qn |
| V 15 (G321) | BSN E3 | bajo + fondo | 0,0274 qn |
| V 68 (G374) | VA D3 | movimiento + fondo | 0,0290 qn |

**Causa.** `writePad`, `writeMovement`, `writeResponse`, `writeBass` y las líneas escritas pueden coincidir en la misma fuente técnica. La deduplicación de `fixSamePitchOverlaps` usa las posiciones ya humanizadas: dos ataques con el mismo `nominalPos` dejan de parecer idénticos. El `max(0.04, …)` crea entonces la residual. `validateMergedTrack` solo busca solapes entre técnicas diferentes y no detecta estos pares de la misma técnica.

**Corrección obligatoria.** Deduplicar **antes de `perform()`** por host, técnica, canal, altura y ataque nominal. Suprimir la respuesta generada cuando duplica una dirección escrita; suprimir el fondo cuando una dirección o el bajo ya cubren exactamente ese ataque; suprimir el movimiento cuando el fondo ya lo cubre. Después de la interpretación, exigir cero solapes de igual altura/canal en hosts AT, salvo un modo legato expresamente autorizado. Añadir una regresión con los 16 casos y prohibir residuales de 0,04 qn creadas por el saneado. No corregir estos eventos manualmente en REAPER.

## B02 — Las resoluciones internas añaden una nota sin retirar la que debía resolver

**Compases y pistas.** `writeSpecialContinuity/addInternal` inserta la nota objetivo, pero no recorta ni sustituye la séptima/suspensión de la misma voz. Seis casos producen solape directo; al durar el añadido 0,45 qn, quedan fuera del umbral de 0,9 qn de `findClashes`.

| Compás local (global) | Pista | Resultado actual | Corrección concreta |
|---|---|---|---|
| I 36 (G36), beat 3 | V2 Long | G4 sostenido + F♯4 durante 0,45 qn | Terminar G4 y comenzar F♯4 en la misma voz, sin solape. |
| I 44 (G44), beat 3 | V2 Long CS | G4 sostenido + F♯4 | Sustituir G4 por F♯4 en ese punto. |
| II 36 (G92), beat 3 | V2 Long | G4 sostenido + F♯4 | Sustituir G4 por F♯4; conservar C♯ para su resolución posterior. |
| IV 90 (G306), beat 2,5 | V2 Long | G4 sostenido + F♯4 en la última corchea | Realizar el 7–6 como G4→F♯4 en una sola voz; mantener C♯4→D4 en V 1. |
| V 24 (G330), beat 3 | V2 Long | G4 sostenido + F♯4 | Sustituir G4 por F♯4 antes de G de 25. |
| V 68 (G374), beat 3 | V2 Long CS | D4 sostenido + C♯5; no es la misma altura de voz | Escribir D4→C♯4 en la voz que sostiene D4 y después C♯4→D4 en V 69. |

**Causa.** Una nota adicional no demuestra una resolución por voz. En los demás puntos de `addInternal` tampoco hay una prueba de que la nota de origen exista en esa misma voz; el hecho de que no siempre haya solape no basta para validarlos.

**Corrección obligatoria.** Sustituir el modelo «añadir resolución» por transiciones de voz con `from`, `to`, tiempo y registro. Recortar la nota anterior un pequeño margen antes del nuevo onset, conservar la duración de la resolución y comprobar el siguiente acorde. Validar también solapes menores de 0,9 qn y la identidad de la voz, no solo el choque resultante.

## B03 — CL y HN encadenan 13 frases de 19–72 s sin aire real

**Causa.** Los fondos se rearticulan o cambian de nota, pero los huecos de release/humanización no alcanzan 0,15 s. El plan exige aproximadamente un máximo de 8 s para una línea continua de viento o metal. Las pausas R02–R03 ya incorporadas no corrigen estos fondos.

**Corrección obligatoria.** Introducir en la realización un silencio nominal de **0,5 qn al final de cada compás propuesto**, medir el hueco después de humanización y mantener la armonía cubierta por otra familia. Es un plan de puntos de corte concreto; si un punto coincide con una voz reescrita por B02/B04, se desplaza dentro de ese compás sin eliminar la resolución. No cambiar las líneas principales de V1/FL ni las pausas ya autorizadas de R02–R03.

| Pista / frase escrita (global) | Duración medida | Finales de compás propuestos para 0,5 qn de aire |
|---|---:|---|
| CL I 49–56 (G49–56) | 22,84 s | I 50, 52, 54 |
| CL II 9–20 (G65–80) | 21,59 s | II 12, 16 |
| CL II 25–40 (G81–96) | 29,12 s | II 28, 32, 35, 38 |
| CL II 69–88 (G125–144) | 36,39 s | II 72, 76, 80, 84 |
| CL IV 53–82 (G269–298) | 60,03 s | IV 56, 60, 64, 68, 72, 76, 80 |
| CL V 1–25 (G307–331) | 59,44 s | V 3, 6, 9, 12, 15, 18, 21, 24 |
| CL V 47–56 (G353–362) | 23,70 s | V 48, 51, 54 |
| CL V 73–80 (G379–386) | 19,18 s | V 75, 78 |
| HN I 17–24 (G17–24) | 22,89 s | I 18, 20, 22 |
| HN I 29–36 (G29–36) | 22,88 s | I 30, 32, 34 |
| HN I 48–56 (G48–56) | 25,74 s | I 48, 50, 52, 54 |
| HN II 53–80 (G109–136) | 50,69 s | II 56, 60, 64, 68, 72, 76, 79 |
| HN IV 17–52 (G233–268) | 71,98 s | IV 20, 24, 28, 32, 36, 40, 44, 48, 51 |

El corte de HN en II 79 evita ocupar la última corchea de II 80, destinada al 7–6. En todos los demás casos debe comprobarse que el hueco efectivo sigue siendo ≥0,15 s tras la compensación de latencia.

## B04 — La selección por acuerdo no realiza la conducción de voces prescrita

**Causa.** `voice()` penaliza distancia y algunas quintas/octavas, pero no recibe objetivos de sensible, séptima, novena o suspensión. El validador comprueba pertenencia al acorde, no la resolución en la misma voz. El fallo aparece en cadencias internas y enlaces, no solo en una lectura subjetiva del resultado.

| Paso local (global) | Conducción exigida | Resultado observado en fondos |
|---|---|---|
| I 23→24 (G23–24) | C♯→D; G→F | V2/HN: C♯4→F4; V2: G4→A4. |
| II 39→40 (G95–96) | C♯→D; G→F♯ | V2: C♯4/G4→F♯4/A4; CL/BSN también C♯→F♯. |
| II 96→III 1 (G152–153) | C♯→D; G→F; B♭→A | C♯4 termina sin D superior; G4→F4 sí aparece; no hay B♭ en 96 ni A en el ataque de III 1. |
| III 20→21 (G172–173) | C♯→D; G→F | V2: C♯4→A3 y G4→F4. |
| III 28→29 (G180–181) | F♯→G; C→B♭ | C4→B♭3 correcto; F♯4→D4 incorrecto. |
| III 64→IV 1 (G216–217) | C♯→D; G→F; B♭→A | V2: C♯4/G4→A3/F4; no se realiza la sensible ni la ♭9 en la misma voz. |
| IV 48→49 (G264–265) | F♯→G; C→B♭ | C4→B♭3 correcto; F♯4→D4 incorrecto. |
| IV 81→82 (G297, segundo pulso→298) | C♯→D; bajo A→D | CL/BSN/TRB: C♯→F♯; el bajo sí hace A→D y la melodía llega a D. |
| V 28→29 (G334–335) | F♯→G; C→B | C4→B3 correcto; F♯4→D4 incorrecto. |
| V 62→63 (G368–369) | C♯→D; bajo A→D | CL/BSN/TRB: C♯→F♯; el bajo y la melodía llegan a D. |
| V 74→75 (G380–381) | C♯→D; bajo A→D | CL/BSN/TRB: C♯→F♯; el bajo y la melodía llegan a D. |
| V 79→80 (G385–386) | C♯→D; G→F♯; E→D/F♯; bajo A→D | V2/CL/VA/BSN: C♯→F♯; V2: G4→A4. El acorde final es completo, pero no la conducción escrita. |

**Corrección obligatoria general.** Incorporar a la generación un mapa de objetivos por transición y `voice`, derivado de `01.voiceLeading`, con posibilidad de fijar altura y registro en cadencias. No basta con aumentar una penalización global. Toda sensible doblada debe resolverse o perder la duplicación; las séptimas y novenas deben conservar preparación y destino. Añadir pruebas explícitas para las 35 entradas de `voiceLeading`.

**Correcciones mínimas concretas para los enlaces y el final:**

- **II 96→III 1:** usar en V2 las voces C♯4/G4/B♭4→D4/F4/A4. Esto realiza las tres resoluciones y completa Dm; VA puede sostener D3 en III 1 en lugar de duplicar F3. Mantener el bajo A→D.
- **III 64→IV 1:** aplicar en V2 el mismo mapa C♯4/G4/B♭4→D4/F4/A4. Reasignar la C♯ grave de HN en III 64 para que no quede otra sensible sin destino; el bajo A→D ya es correcto.
- **V 79→80:** conservar en V 79 V2 C♯4/G4; escribir VA A3, CL E4 y BSN E3. En V 80, V2 pasa a D4/F♯4, VA mantiene A3, CL/BSN pasan a F♯4/F♯3 y el bajo hace A→D. Así C♯→D, G→F♯, E→F♯ y la quinta A queda presente sin cuadruplicar la sensible. No tocar las melodías finales D5/D4.
- **D7→Gm/G de III 28–29, IV 48–49 y V 28–29:** conservar C→B♭/B y fijar F♯4→G4 en la misma voz, en vez de F♯4→D4.

I 56→II 1 contiene D4 en el downbeat y F♯4 a la media negra en V2, pero el cambio Long→Spiccato hace que la resolución de G no sea directa; debe quedar cubierta por el mapa anterior. IV 90→V 1 sí realiza C♯4→D4 en V2, pero queda condicionado a corregir el 7–6 solapado de B02.

# 3. Hallazgos IMPORTANTES

## I01 — La fusión de alturas elimina reataques y cambios de arco escritos

**Compases y pistas.** Hay **23 notas individuales de cuerda ≥8 s**, **11 ≥12 s** y **1 ≥20 s**. No son los 122 s agregados por el lint, sino notas MIDI únicas:

- CB D2, III 49–56 (G201–208): **23,98 s**.
- VC D3 y CB D2, I 1–7 (G1–7): **19,98 s**.
- VC/CB/BSN A2, V 40–48 (G346–354): **19,23–19,24 s**.
- CB D2, I 36–42 (G36–42): **17,17 s**.
- V2 A4, I 1–5 (G1–5): **14,27 s**.
- V2 A3, III 49–52 (G201–204): **11,98 s**.

**Causa.** `writePad` y `writeBass` hacen `old.len += row.len` cuando se repite altura, incluso al cambiar acorde o unidad formal. En III 49–56, CB no rearticula en 51, 53 ni 55; en V 40–48, el pedal A atraviesa A7/Asus4 sin nuevo ataque; en I 1–8 no se marca con un nuevo arco la segunda unidad que empieza en 5.

**Corrección.** Conservar ligadura solo cuando esté escrita. Rearticular III 51/53/55, V 41/43/45/47 e I 5; en pedales que no deban interrumpirse, usar nueva nota con cambio de arco y note-off anterior limpio, sin silencio. Dividir también en todo cambio de sección o símbolo cuando la unidad exija renovación. Validar por separado duración de nota y duración de frase; una frase larga con reataques no es un error.

## I02 — Cuatro articulaciones iniciales dependen del orden de eventos en el mismo tick

**Compás y pistas.** En G1, V2 y VA reciben keyswitch **1 = Long CS** a tiempo cero junto con sus primeras notas; VC y CB reciben **0 = Long** en las mismas condiciones. No hay pre-roll negativo.

El array coloca primero el keyswitch y su altura es inferior a las notas musicales. El cargador Lua inserta notas, después CC y ejecuta `MIDI_Sort`. Esto documenta la construcción, pero no demuestra por sí solo cómo la versión cargada de Kontakt procesará los note-ons de igual PPQ.

**Corrección técnica antes de cargar.** Guardar/seleccionar Long CS como articulación inicial de V2/VA y Long en VC/CB, o realizar una prueba expresa de same-tick que confirme la articulación iluminada y la primera nota. No anticipar el downbeat ni mover las notas escritas. La prueba es de host, no de escucha estética.

## I03 — El validador permite un falso `PASS_STATIC`

**Causa y alcance.** El informe actual no es una cobertura suficiente de los riesgos encontrados:

1. `validateMergedTrack` no comprueba solapes de igual altura/canal dentro de una misma técnica: pasan los 16 casos de B01.
2. `findClashes` exige 0,9 qn de longitud y solape: no ve las resoluciones de 0,45 qn de B02.
3. Los checks de realización prueban alturas, duraciones, transposiciones y acorde, pero no las resoluciones de `voiceLeading`: pasa B04.
4. El `c.N` del lint de aire señala el inicio de la **última** nota de la frase, no el comienzo de la frase; usarlo como localización única desplaza el diagnóstico.

**Corrección.** Añadir invariantes independientes para B01/B02/B03/B04; imprimir inicio y fin de cada frase, técnica, familia y número de notas; distinguir aire de viento, cambio de arco y ostinato corto. Una salida solo debe aprobar cuando esas reglas nuevas pasen, no cuando simplemente no haya excepciones JavaScript.

# 4. Hallazgos MENORES

## M01 — Nueve avisos de aire/resistencia no requieren cambiar notas

- **V2 Spiccato:** avisos que terminan en G80 (II 24), G127 (II 71), G136 (II 80), G292 (IV 76) y G362 (V 56). Son ostinatos con reataques, no notas sostenidas ni frases de viento. No introducir pausas genéricas.
- **V1 PERF:** G36 (I 36), G95 (II 39) y G136 (II 80). Son melodías con múltiples onsets y cambios de arco posibles; el aviso agregado no demuestra una imposibilidad.
- **TPT:** G363 (V 57), «9 bars in a row». El tramo V 49–57 contiene los silencios reales ya escritos en 52, 54 y 56. No añadir otro reposo solo para satisfacer una regla de compás completamente vacío.

**Corrección de diagnóstico.** Excluir shorts del lint de frase sostenida, medir cambios de arco por reataques y hacer que la regla de TPT reconozca los huecos reales. La fatiga percibida del ostinato sí se revisará en escucha, pero estos nueve avisos no son bloqueantes.

## M02 — Segundas graves generadas: riesgo de claridad, no error de acorde

**Compases y pistas.** En III 34 (G185), V2/HN contienen A3 contra B♭3; en III 42 (G193), VA/V2 contienen A3 contra B♭3; en III 59–60 (G210–211), VA E♭3 suena contra VC/BSN D3. Son realizaciones de B♭maj7/D y E♭/D previstas, con resolución o función documentada. No se corrige el acorde por el número del informe.

**Corrección condicionada a escucha.** Si resultan turbios, reducir primero la duplicación de la voz de movimiento o abrir el registro, manteniendo la sensible/séptima y su resolución. No elevar automáticamente todos los graves ni cambiar E♭/D.

# 5. Comprobaciones superadas y clasificación de los informes

- Estructura: **386 compases, 898,545455 s, 36 secciones, 21 pistas instrumentales y 6 buses vacíos**. La plantilla y los tempos coinciden con la arquitectura.
- Cobertura: **60 frases fuente, 1.496 notas fuente, 1.668 asignaciones realizadas, 5.773 notas interpretadas y 6.082 notas incluidos switches**. R01–R03 están incorporados en la salida.
- Rangos, guitarra y síntesis: sin errores estáticos nuevos. GTR conserva 194 notas, un Sustain y 194 String Force; SYN queda en sus ventanas y sin CC de SSO.
- Bridge: **280 eventos anticipados reasignados, `unresolved=[]`, cero eventos negativos, cero onsets idénticos duplicados y cero notas fuera de los límites finales de sus items**. Los 16 problemas de B01 son solapes de notas con onsets ligeramente distintos, no pérdida de cobertura.
- Los items extendidos conservan posiciones absolutas; no se encontraron CC simultáneos con valores contradictorios. La extensión de items no equivale a duplicación de notas.
- Fondos: en los segmentos sonoros no falta ninguna tercera estructural ni aparece un bajo contradictorio. El único segmento sin tercera ni bajo es III 48 (G200), donde no hay notas nominales y solo puede quedar la cola de release de las anteriores. En **102 combinaciones sección/pista de fondo** no se detectaron quintas/octavas paralelas ni llegadas ocultas con salto de la voz superior.
- Choques: hay **213 pares en 68 compases**, correspondientes a **144 combinaciones únicas de compás y alturas**. Con el bajo del slash chord incluido, **65 pares** tienen ambas clases en el acorde; **29** enfrentan exclusivamente material generado y todos pertenecen al acorde/bajo. Los demás informes se revisaron por rol y conducción; una disonancia melódica no se eleva a bloqueante por su intervalo, mientras B04 recoge las que sí incumplen la resolución escrita.
- Cierre: V 80 (G386) contiene D en bajo y melodía, tercera F♯ y quinta A; no hay fade ni epílogo. Su falta es la conducción de llegada descrita en B04, no un acorde final incompleto.

# 6. Qué queda para pruebas técnicas o escucha, sin convertirlo en bloqueo automático

1. **III 48:** ninguna nota nominal cruza el compás. Confirmar que el release de los patches produce la cola prevista, sin dar por hecha su duración ni añadir ataques en pulsos 2–3.
2. **Claridad y jerarquía:** M02, audibilidad de líneas HN/VC de sección, guitarra frente a cuerda, equilibrio M1/M2 y diferencia de agresividad entre IV y V.
3. **Calibración de biblioteca:** keyswitches reales, latencias, CC/velocity, estados Kontakt no vacíos y comportamiento de legato. I02 debe resolverse antes de la primera carga.
4. **TIMP:** comprobar tecla→altura/octava de D=50/A=57/G=55 antes de fijar afinación; no inferirlo de un render.
5. **ReaSynth:** inspeccionar parámetros y aplicar DC remover solo si corresponde al Pulse Width cargado; comprobar que el filtro y el nivel no desplazan a la orquesta.
6. **Calidad sonora:** render por secciones y escucha humana de stems. No se afirma que el mockup suene bien ni que esté terminado.

# 7. Condición para una nueva revisión

1. Corregir B01–B04, incorporar I01/I03 y regenerar toda la salida.
2. Exigir cero duplicados/solapes no autorizados, resoluciones por voz verificadas, aire efectivo de vientos y conservación de estructura, rangos, R01–R03 y cierre.
3. Resolver la articulación inicial de I02 y las pruebas técnicas de hosts.
4. Solo entonces aplicar el build y realizar la escucha por secciones.

**Hasta completar esos pasos, el veredicto es NO APLICAR.**
