# EL ATLAS DE LA ÚLTIMA LUZ
## 04 — Revisión musical y técnica independiente previa a MIDI

**Alcance.** Comparación de `.kimi-input/Quiero crear un ÁLBU.txt`, `00-direccion.md`, `01-armonia.json`, `02-melodias.json` y `03-orquestacion.md`, usando `validate-generated-midi.md`, `user-taste.md`, `orchestration-errors-checklist.md`, `instruments.json` y `src/music/core/pitch.js`. No se ejecutó REAPER, no se escribió MIDI y no se modificó ninguno de los archivos revisados.

**Método.** Se analizaron las 52 frases y sus **1.261 notas escritas** más **166 silencios**; además se comprobaron por separado las tres células M1–M3. Un filtro basado en `parseChord` localizó **366 ataques no pertenecientes literalmente al acorde**, que después se revisaron en contexto: vecinos, pasos, suspensiones, extensiones, cambios de acorde a mitad de compás y resoluciones entre compases. No se considera errónea una nota solo por no pertenecer a la tríada.

## Veredicto

**NO es apta para programación en su estado actual. La arquitectura formal SÍ es una base apta después de corregir los 17 bloqueantes.** El viaje global, las duraciones, las secciones, los enlaces entre movimientos y la jerarquía orquesta/guitarra/síntesis son coherentes en lo esencial. El bloqueo no obliga a rehacer el concepto ni la forma: obliga a unificar la armonía usada por cada especialista, reasignar/revocear las líneas imposibles, completar los arpegios de guitarra y eliminar dos incompatibilidades de técnicas en un mismo host.

Los **18 hallazgos importantes** deben corregirse o recibir una justificación musical explícita antes de fijar el mockup; los **4 menores** son principalmente de datos y redacción, pero conviene sanearlos para que la validación automática posterior no interprete mal las respiraciones, las cadencias o las zonas de registro.

| Severidad | Número de hallazgos |
|---|---:|
| **BLOQUEANTE** | **17** |
| **IMPORTANTE** | **18** |
| **MENOR** | **4** |
| **Total** | **39** |

Algunos hallazgos agrupan varias notas o compases con la misma causa; el detalle de cada uno aparece abajo. La numeración de compases es siempre local al movimiento.

---

# 1. Hallazgos BLOQUEANTES

## B01 — I, cc. 30–32 — `I_B_orquesta_29_36`

- **Causa:** la melodía sigue `Do–Re7–Sol`, pero `01-armonia` escribe `Bm–C–D7`. No es una simplificación: en 30, **C5** se sostiene una negra sobre **Bm**, donde es ♭9, y pasa después a F♯4, sin resolución por grado; E5 es una cuarta/undécima sobre Bm al inicio del mismo compás. En 31, la sucesión F♯4–A4–D5–C5–A4 está claramente pensada para D7, no para C; en 32, B4–D5–G4 encaja en Sol, no en D7.
- **Corrección específica:** conservar la melodía y cambiar `01-armonia` a **30 C, 31 D7, 32 G**, dejando 29 G y 33 G como están. Actualizar `voiceLeading` de I 25–36: la segunda confirmación D7–G pasa a **31–32**, no a 32–33. Cambiar también `harmonyGuide` de 30–32 solo si se decide otra progresión en dirección; no mantener ambas versiones.

## B02 — II, cc. 17–24 — `II_A_periodo_2`

- **Causa:** `harmonyGuide` y `01-armonia` difieren en 18, 19, 20, 22 y 23. Con la armonía de `01`, **F♯5 de 19, pulso 2**, es una cuarta aumentada sobre C mayor, en pulso fuerte y con una negra de duración; no está preparada ni resuelve como suspensión. La escritura de 18 sí funciona sobre G: C5 es 4–3 y baja a B4. En 23, la guía escribe Em/G mientras el plan exige el seis-cuatro cadencial D/A.
- **Corrección específica:** fijar en los cuatro documentos la sucesión de `01`: **17 D, 18 G, 19 C, 20 A7, 21 G, 22 Em7/G, 23 D/A, 24 A7**. En 19 cambiar **F♯5 (78) a F5 natural (77)**; así F5 baja a E5 en el pulso 3 y el préstamo modal queda audible sin el choque F♯/C. Actualizar la guía y la explicación de conducción, incluida la resolución D/A→A7 de 23–24.

## B03 — II, cc. 29–32 — `II_Aprima_colectiva`

- **Causa:** `00-direccion` y `02-melodias` presentan un bloque de Do mayor en 29–32; `01-armonia` lo sustituye por D–C–G–A7. La melodía contiene F natural en 29 y una **C5 de dos negras en 32**. Si A7 incluye su sensible C♯, como exige `voiceLeading`, esa C natural produce un choque de tercera menor/mayor y no resuelve: termina el compás en D5.
- **Corrección específica:** mantener el bloque previsto por dirección y escribir en `01-armonia` **29 Cadd11, 30 Cadd9, 31 C/G, 32 C**. Cadd11 hace explícito el color de F5 en 29 como gesto modal de M2; Cadd9 conserva la transformación interior descrita por la melodía. Rehacer la conducción 29–33 con notas comunes de la familia C y entrada limpia en D de 33. No duplicar C♯ sobre A7 en 32 porque ese A7 deja de existir en esta versión.

## B04 — II, cc. 33–36 — `II_Aprima_colectiva`

- **Causa:** la guía contiene D–G–D/F♯–A; `01` contiene D–Bm–G–A7. En 34, **D6–C6–B5** sobre Bm introduce C natural como ♭2 fuera del modo y dentro de una soldadura que debería permanecer modal; en 35, A5–F♯5–D5–A4 está escrito como arpegio de Re, no como melodía de Sol. La guía sí sostiene esas notas.
- **Corrección específica:** adoptar **33 D, 34 G, 35 D/F♯, 36 A7** en `01-armonia`, conservando A7 aunque la guía abrevie A. Así C6 de 34 es 4–3 sobre G y baja a B5, y F♯5 de 35 vuelve a ser tercera de D/F♯. Actualizar la descripción tonal y la conducción de 33–37.

## B05 — II, cc. 41–56 — `II_B_paisaje`

- **Causa:** hay seis desacuerdos: 43 C/D7, 44 D7/G, 46 C/Em, 51 C/Em7, 52 A7/F♯7 y 53 D/Bm, expresados aquí como `guía/plan`. La melodía de 43 es G–E–C–G y la de 44 F♯–A–C–D: encaja en C→D7, no en D7→G. En 52, **G5 sobre F♯7** es ♭9 no preparada y salta a F♯4 en otra octava, sin la resolución G5→F♯5 en la misma voz; sobre A7, en cambio, G5 es séptima y E5/C♯5 son chord tones. La segunda confirmación F♯7–Bm de 52–53 también contradice el regreso a dominante solicitado por `00-direccion`.
- **Corrección específica:** adoptar en `01-armonia` **43 C, 44 D7, 46 C, 51 C, 52 A7, 53 D**. Mantener 45 G, 47 F♯7, 48 Bm, 49 Bm, 50 G y 54–56 G–Em7–A7. La confirmación de Sol queda en **44–45** y la de Bm solo en **47–48**. Reescribir la conducción de 51–56 como C–A7–D–G–Em7–A7 y eliminar la segunda modulación a Bm.

## B06 — II, cc. 57–60 — `II_desarrollo_obstaculo`

- **Causa:** el plan escribe D–G/D–C/D–D, mientras la secuencia melódica realiza otra armonía. En 58, F♯–C♯–B–C♯–A–D forma **Bm9/D**, no G/D; C♯ sobre G/D es una undécima aumentada. En 59, A–E–D–E–C♯–F♯ forma **Dmaj9**, no C/D; C♯ y F♯ contradicen directamente el C natural del acorde escrito.
- **Corrección específica:** fijar **57 D, 58 Bm9/D, 59 Dmaj9, 60 D**, siempre con D en el bajo. Esto conserva el pedal de `00-direccion` y hace que cada nota de 58–59 sea un componente explícito del acorde. Sustituir en la guía los rótulos genéricos `Re5(pedal)`/`Re con color de Sim` por esos acordes completos y reescribir la conducción 57–61.

## B07 — II, cc. 63–68 — `II_desarrollo_obstaculo`

- **Causa:** 63 figura como Bb en la guía y Gm en el plan; los cambios de 66–68 están desplazados o son distintos. Con `01`, en 66 **E5 sobre Bb** es ♯4 sostenida una negra; en 67 **C♯5 sobre C** ocupa el segundo pulso armónico; en 68 F♯5, E5 y C♯5 suenan inicialmente sobre Gm. La guía, en cambio, asigna C/Gm en 66, Gm/A7 en 67 y A7/A7 en 68, que sí explica la melodía.
- **Corrección específica:** mantener **63 Gm** y corregir la guía en ese compás. Fijar **65 C/Gm, 66 C/Gm, 67 Gm/A7, 68 A7/A7** en `01-armonia`. En 68 los dos ataques de pulsos 1 y 3 rearticulan el mismo A7; no se inventa un Gm inicial. Actualizar `multipleChordBars` solo en la descripción, conservando los ataques en pulsos 1 y 3, y rehacer la conducción hasta el pedal A7 de 69.

## B08 — III, c. 31 — `III_desarrollo_coste`

- **Causa:** sobre **D7**, el fragmento contiene **C♯5 y B4**. C♯ es séptima mayor y colisiona con la séptima C natural de D7; B natural es sexta y está fuera del campo de Sol menor que la cadencia D7–Gm debe confirmar. La salida a G4 de 32 no corrige esas dos alturas.
- **Corrección específica:** sustituir el fragmento por **A4 (0,5)–E5 (0,5)–D5 (1)**, conservando el silencio de una negra del pulso 3. A4–E5 mantiene la quinta inicial de M2; E5–D5 conserva la segunda descendente; todas son notas de D7 o su novena y la llegada a G4 de 32 queda limpia. Mantener en voces interiores F♯→G y C→Bb.

## B09 — III, cc. 57–64 — `III_eleccion_57_64`

- **Causa:** la guía despliega unidades de dos compases; `01` desplaza la secuencia un compás. Con `01`, Bb4/C5 de 59 suenan sobre Asus4; D5 de 60 no resuelve a C♯ sobre A7b9; B4 de 61 choca con Bb de Gm9; A4 de 62 es ♯4 sobre Eb/D; C♯5 y G5 de 63 contradicen Asus4. Con la guía, esas mismas notas quedan sostenidas por Gm9, Eb/D, Asus4 y A7b9 en los lugares correctos.
- **Corrección específica:** fijar **57–58 Gm9, 59–60 Eb/D, 61–62 Asus4, 63–64 A7b9** en `01-armonia` y `00-direccion`. Cambiar el ritmo armónico declarado a **un acorde por unidad de dos compases**. Rehacer `voiceLeading`: en 62→63, D–C♯; en 64→IV 1, C♯–D, G–F y Bb–A. La cadencia y la nota objetivo A4 de 64 ya son correctas.

## B10 — IV, c. 47 — `IV_desarrollo_peso_compartido`

- **Causa:** **Ab5**, una negra en el segundo pulso, no pertenece a Cm ni al campo declarado de Sol menor; tampoco resuelve a G, sino que salta a F♯ en 48. Es una alteración no prevista en una sección cuya dirección armónica ya está cerrada.
- **Corrección específica:** en coordinación con la revisión de registro B14, escribir 47 como **D4 (0,5)–A4 (0,5)–G4 (1)** y conservar el silencio final. D–A mantiene la quinta de M2 y A–G la segunda descendente; D es novena breve de Cm, A es sexta que baja a G y toda la célula queda dentro de Sol menor.

## B11 — I, II y IV — arpegios de guitarra no especificados

- **Causa:** `02-melodias` declara expresamente que los arpegios no están escritos. Sin embargo, la dirección y la orquestación exigen arpegio en **I 25–28, II 41–48 y IV 21–28**. En II solo existen las notas melódicas de 45–46; no hay contenido para el arpegio de 41–44 ni 47–48. No se puede programar esa función ni validar su digitación a partir de una etiqueta verbal.
- **Corrección específica:** antes de MIDI, añadir capas de arpegio con onsets, duraciones, notas, cuerda, traste, posición, dedo izquierdo y dedo derecho, usando la armonía ya corregida. Separar estas capas de los temas monofónicos y definir qué notas deben seguir resonando. En II, conservar la respuesta escrita de 45–46 y construir el apoyo alrededor sin duplicar el bajo. En la configuración de Ample, quitar V de la frase «arpegios delicados I/IV/V» si V 65–68 seguirá siendo únicamente la melodía ya escrita.

## B12 — II, varios pasajes — rangos absolutos de HN y TPT

### II 17–20 — `II_A_periodo_2`

- **Causa:** HN a6 recibe **F♯5 = 78 en 19**, por encima de su rango completo 35–77; E5 = 76 de 19–20 también supera el rango práctico 41–74 y contradice el carácter cómodo anunciado.
- **Corrección específica:** HN conserva 17–18; asignar **19–20 a V1 PERF**, que admite esas alturas, con el relevo en el límite de miembro de 19. HN puede reentrar solo con notas interiores ≤74 en una sección posterior.

### II 47–48 y 53–56 — `II_B_paisaje`

- **Causa:** `02` asigna 47–48 a trompas, pero **F♯5 = 78 en 47 y 48** excede el rango completo. `03` asigna esos compases a VC, cuyo rango declarado en la fila es 57–69, mientras la línea llega a 78. E5 = 76 de 55–56 también excede el rango práctico de HN.
- **Corrección específica:** seguir la asignación de `03` a **VC en 45–48**, transponiendo **47–48 una octava abajo**; la línea queda en Bb3–F♯4 y conecta con F♯4 de 49. Transponer igualmente **53–56 una octava abajo para HN**, dejando su registro dentro de 53–69 y reservando 49–52 a maderas. Actualizar los leads y los rangos impresos.

### II 81–88 — `II_climax_81_88`

- **Causa:** `02` nombra a las trompetas como lead desde 81, pero la línea contiene **D6 = 86 en 84, 86 y 87, y E6 = 88 en 86**; el rango completo de trompeta termina en 84 y el práctico fijado por `03` en 81. B5 = 83 de 81, 82, 85 y 86 también supera ese rango práctico. `03` asigna simultáneamente la melodía a V1, por lo que los documentos no definen una realización única.
- **Corrección específica:** adoptar `03`: **V1 PERF lleva toda la línea**. Escribir una reducción independiente de TPT dentro de **55–81**, con acordes/acentos y sin copiar D6/E6; cambiar el lead de `02` a «V1 director, TPT como refuerzo». No bajar solo notas aisladas dentro de un salto motívico.

## B13 — III, cc. 45–47 — `III_crisis_M2_roto_45_47`

- **Causa:** HN a6 enuncia M2, pero contiene **A5 = 81 y G5 = 79**, fuera de su rango completo, además de F5 = 77, Eb5 = 75 y E5 = 76 fuera del práctico. `03` dice al mismo tiempo «HN ≤72». La superposición con M3 también queda innecesariamente comprimida en el mismo registro agudo.
- **Corrección específica:** transponer **toda esta capa M2 una octava abajo** para HN: queda aproximadamente entre A3 y A4, conserva ritmo, contorno y mutilación final, y separa el plano de M3 en V1. Actualizar el campo `register` y el límite de HN; no llevar la transposición a la capa M3.

## B14 — IV, cc. 41–82 — asignaciones de registro y rango

### IV 41–52 — `IV_desarrollo_peso_compartido`

- **Causa:** VC llega a G5 = 79 y F5 = 77 en 43, fuera de su práctico 76 y del «registro medio» de la sección. HN recibe **G5 = 79 en 49 y 50**, fuera de su rango completo, y Eb5/E5 en 50–52 fuera del práctico. CL llega a D6 = 86 en 48, extremo innecesario antes del clímax.
- **Corrección específica:** transponer **41–52 una octava abajo**, manteniendo la rotación VA→VC→CL→HN; aplicar en 47 la sustitución de B10. El relevo CL→HN queda entonces en registros medios y el D7–Gm de 48–49 conserva sus notas.

### IV 61–64 — `IV_recon_M2_61_64`

- **Causa:** `02` asigna la línea a HN/cuerdas, pero A5 = 81, G5 = 79 y B5 = 83 son imposibles para HN; `03` la asigna a V1, que sí puede tocarla.
- **Corrección específica:** adoptar **V1 PERF como única dirección original** y no doblarla literalmente con HN. Si se desea el color de trompa, añadir solo notas de apoyo ≤74, no una copia de la línea. Unificar `lead` y `placements`.

### IV 65–68 — `IV_recon_super_M2_65_68`

- **Causa:** HN recibe A5 = 81, G5 = 79 y F♯5 = 78, fuera de rango completo; VC, si duplica la capa como anuncia `02`, también supera su práctico 76.
- **Corrección específica:** bajar **HN una octava** y dejar **VC únicamente en el bajo**, sin el doblaje agudo. V1/maderas conservan M1 en su octava escrita.

### IV 77–82 — `IV_climax_M2_77_82`

- **Causa:** TPT recibe **C♯6 = 85 en 81 y D6 = 86 en 82**, fuera de su rango completo; B5 = 83 de 80 supera el práctico. La misma línea original es aún menos viable para HN. Además, M2 queda por encima de la línea M1 que supuestamente dirige.
- **Corrección específica:** aplicar conjuntamente I17: **M1 sube una octava en V1/FL**; **HN toca M2 una octava abajo**; **TPT realiza una reducción ≤81**, con D5 o A5 en el acorde final, mientras V1/FL sostienen el D6 estructural. Mantener los descansos de 78 y 80 y la retirada en 83. No enviar C♯6/D6 a TPT ni a HN.

## B15 — V, varios pasajes — rango de HN y protección de TPT

### V 7–8 y 9–24 — introducción y `V_A_regreso_1/2`

- **Causa:** E5 = 76 de 8 supera el práctico de HN. En A, la codirección de HN incluye A5 = 81, G5 = 79, F♯5 = 78 y B5 = 83 en 11 y 15, todas fuera de su rango completo o práctico; E5 = 76 también aparece en 10 y 16. En 23–24, F♯5 = 78 supera el rango completo. Los descansos declarados no coinciden siempre con la continuidad escrita.
- **Corrección específica:** bajar **HN 7–10 una octava**; en **11–12 HN reposa** mientras V1 aplica la reducción de registro I16. HN toca **13–14 en la octava escrita** —máximo D5 = 74— y reposa **15–20**, obteniendo una respiración real después de 14. HN toca 21–22 como está y **23–24 una octava abajo**. V1 cubre la melodía en todos los huecos.

### V 41–48 — `V_retrans_M2_41_48`

- **Causa:** HN recibe F♯5 = 78, A5 = 81 y G5 = 79, fuera de rango; las cuerdas graves no deben duplicar automáticamente esas mismas alturas.
- **Corrección específica:** bajar **toda la entrada HN una octava** y mantener VC/CB en el bajo, sin doblar M2. V1/maderas conservan M1 en la octava escrita.

### V 49–56 — `V_A2_cielo_compartido`

- **Causa:** la continuación M2 asignada a HN contiene A5 = 81, G5 = 79, F♯5 = 78, B5 = 83, C♯6 = 85 y E6 = 88 en 51–52, además de notas fuera del práctico en 55–56. Una sola octava de descenso no basta en 52: E6 se convertiría en E5 = 76, todavía por encima del práctico de HN.
- **Corrección específica:** V1 ejecuta M2 en la octava escrita; **HN lo refuerza dos octavas abajo en 51–52** —registro resultante 50–64— y **una octava abajo en 55–56** —registro resultante 57–67—. Mantener los reposos de HN fuera de esos enunciados y no enviarle C♯6/E6.

### V 57–64 — `V_climax_57_64`

- **Causa:** HN recibe F♯5 = 78 y G5 = 79 en 59–60. TPT permanece activo hasta 64, pero la única línea escrita alcanza **D6 = 86 en 63–64**, imposible para TPT si se copia como doblaje.
- **Corrección específica:** bajar **HN 59–60 una octava**. Asignar **D6 de 63–64 solo a V1/FL**; escribir TPT en **D5 o A5** en ese acorde y mantener todo lo demás ≤81. La PAC sigue teniendo D en la melodía y en el bajo.

### V 79–80 — `V_coda_final_73_80`

- **Causa:** HN recibe **F♯5 = 78** en 79, fuera de su rango completo, y E5 = 76 fuera del práctico.
- **Corrección específica:** bajar **la respuesta HN de 79–80 una octava**, terminando en D4, mientras V1/maderas concluyen en D5. Así se conserva la octava final sin exigir F♯5 a la trompa.

## B16 — I, cc. 45–48 — VC All techniques

- **Causa:** la misma instancia VC AT debe ejecutar **Spiccato** en los tres ataques y **Long** en el bajo sobre La. Si el bajo se sostiene bajo los ataques, exige dos técnicas simultáneas, precisamente lo que la arquitectura de un solo host prohíbe.
- **Corrección específica:** en la plantilla base, asignar los ataques Spiccato solo a **VA** y dejar **VC Long** con CB en el bajo. Si se quiere conservar también VC Spiccato, hace falta una segunda instancia revisada; no enviar Long y Spiccato al mismo canal del mismo host.

## B17 — II, cc. 89–96 — VC All techniques

- **Causa:** VC AT tiene fragmentos M3 en **Long CS** y bajo en **Long**. Son dos articulaciones distintas potencialmente simultáneas en una sola instancia.
- **Corrección específica:** usar **Long CS para toda VC**, incluida su nota de bajo/divisi; CB y BSN permanecen en Long. La coda es pp/mf y admite esa sordina común. No crear una segunda instancia salvo que se decida deliberadamente mezclar VC con y sin sordina.

---

# 2. Hallazgos IMPORTANTES

## I01 — I, c. 18 — `I_Aprima_respuesta`

- **Causa:** D5 dura una blanca sobre C mayor. Es una novena melódica en pulso fuerte que salta después a B4 sobre G; no hay resolución D→C ni una designación Cadd9 que la convierta en color estructural. La novena no está preparada en la misma voz.
- **Corrección específica:** dividir D5 en **D5 (1) + C5 (1)** en los pulsos 3 y 4 del compás. Se conserva el contorno y la novena queda resuelta por grado antes del B4 de 19. No cambiar el acorde de 18.

## I02 — I, c. 21 — `I_Aprima_respuesta`

- **Causa:** la guía escribe Em; `01` exige Emadd9/D. Omitir el bajo D y el add9 rompe la conducción A7→Emadd9/D descrita en 20–21 y cambia la función del pasaje.
- **Corrección específica:** escribir **Emadd9/D** en la guía y en cualquier especificación de acompañamiento; mantener C♯→D y G→F♯ de la voz interior, con F♯→G en 22.

## I03 — I, cc. 37–42 — `I_desarrollo_37_44`

- **Causa:** la guía simplifica por parejas, pero no coincide con `01`: 37 D5/C/D, 38 D5/G/D, 40 C/D/G/D y 41 G/D/C/D (`guía/plan`). Las voces superiores y la explicación de las disonancias cambian según qué archivo se use.
- **Corrección específica:** fijar la sucesión detallada de `01`: **37 C/D, 38 G/D, 39 C/D, 40 G/D, 41 C/D, 42 G/D**, con D inmóvil en el bajo. Actualizar los cuatro valores de la guía. Las notas melódicas se conservan, pero la revisión posterior debe comprobar sus resoluciones contra esta sucesión, no contra el D5 genérico.

## I04 — II, III y V — siete símbolos abreviados que cambian bajo, extensión o cadencia

- **Causa:** quedan diferencias literales no cubiertas por los bloqueantes: **II 76 A/A7; III 9 F/F6; III 41 Eb/Ebmaj7add9; V 22 Em/G/Em7/G; V 23 A7/D/A; V 37 Em/Emadd9/D; V 52 A/A7**, otra vez como `guía/plan`. En III 9 y 41 y V 37 no son meras grafías: intervienen en la conducción escrita. En V 23, A7 anticipado elimina el seis-cuatro D/A previsto antes de la semicadencia.
- **Corrección específica:** copiar exactamente los símbolos de `01`: **II 76 A7; III 9 F6; III 41 Ebmaj7add9; V 22 Em7/G; V 23 D/A; V 37 Emadd9/D; V 52 A7**. No transportar estas abreviaturas a las pistas de acompañamiento.

## I05 — III, cc. 50 y 52 — `III_ausencia_49_56`

- **Causa:** el plan estructural declara D5 sin tercera en 49–52, pero la melodía escribe **F4** en 50 y 52. No es un error de altura contra Re menor, pero sí una contradicción con la ambigüedad modal solicitada si F también aparece en el acompañamiento.
- **Corrección específica:** mantener **D/A únicamente en VC/CB** y declarar F4 como **tercera exclusivamente melódica**, sin doblarla. En 52 documentar su salida **F4→E4** al add9 de 53; en 50 explicar F–A como color del fragmento M3, no como fijación de la tercera estructural. Si se dobla F en el pedal, cambiar formalmente el acorde a Dm y actualizar `00/01`; no llamarlo después D5.

## I06 — III, cc. 26, 34 y 42 — extensiones audibles ausentes del símbolo

- **Causa:** D4 de 26 sobre Eb es séptima mayor; A4 de 34 y 42 sobre Bb/D es séptima mayor. Son colores posibles y en 26/42 hay salida por grado al cambiar de acorde, pero los símbolos Eb y Bb/D no los declaran ni la explicación los distingue de una nota incorrecta.
- **Corrección específica:** escribir **26 Ebmaj7** y **34/42 Bbmaj7/D**. Documentar D4→C4 al entrar Cm en 27, A4 como color que reaparece como raíz de A7 en 35 y A4→G4 al entrar Gm9 en 43. No añadir maj7 a otros Bb del movimiento por analogía automática.

## I07 — IV, cc. 61–64 — `IV_recon_M2_61_64`

- **Causa:** F5 de 62 sobre G es séptima, pero el último salto la lleva a B5 sin bajar a E. En 63, F5 sobre C dura 1,5 negras y pasa a G5 antes de llegar a E5 en 64. Además, **F5–B5 es cuarta aumentada**, no la cuarta justa del M2 original; puede ser una transformación doria válida, pero no está explicada.
- **Corrección específica:** declarar 62 como **G7 de color, no dominante secundaria de una nueva región**, y explicar F–B como arpegio 7→3 que preserva el salto ascendente con calidad modal transformada. En 63 dividir **F5 (1) + E5 (0,5)** antes de G5 para realizar la 4–3 sobre C. Mantener el segundo enunciado E5–A5 como recuperación de la cuarta justa. Si no se acepta el color G7, hay que reescribir el primer enunciado completo, no borrar solo F5.

## I08 — IV, c. 68 — `IV_recon_super_M2_65_68`

- **Causa:** la cadencia asigna como nota objetivo **F♯5 = 78** sobre A7. Es una 13.ª, no un chord tone de A7, y la voz guarda silencio antes de que D mayor entre en 69. La explicación «salto recuperado» no resuelve por sí sola esa tensión.
- **Corrección específica:** conservar C♯5→F♯5 como cuarta recuperada y marcar F♯ como **13.ª anticipatoria de la tercera de D mayor**. Rearticular/sostener F♯ en una voz interior de V1 o maderas al entrar 69, sin añadir esa altura a HN; así la rearmonización la convierte audiblemente en consonancia sin añadir una nota que cruce la barra en la capa M2.

## I09 — V, c. 68 — `V_coda_guitarra_65_68`

- **Causa:** la última nota de guitarra es **B3 sobre Asus4**, una novena que no resuelve en la misma línea; la orquesta entra en 69 con E5. El `targetPitch = 59` fija además esa novena como objetivo de la respuesta, pese a que el plan armónico escribe la resolución interna D–C♯ y la llegada a D en 69.
- **Corrección específica:** dividir la última negra en **B3 (0,5) + A3 (0,5)** en los pulsos 4 y «4 y». La digitación es inmediata: B3, cuerda 2 al aire; A3, cuerda 3 traste 2, dedo 2, posición I. Cambiar el objetivo final a **A3 = 57**. La orquesta conserva independientemente D–C♯ en 68 y C♯→D en 69.

## I10 — II, cc. 1–8 — `II_intro_carrera`

- **Causa:** `00/03` piden primero bajo/ostinato y la cabeza de M2 en HN solo en 5–8, pero `02` asigna a HN fragmentos melódicos ya en 1–4. Esto anticipa material cuya entrada estaba reservada y contradice el reparto. HN llega además a E5 = 76 en 7–8, fuera de su zona práctica y del rango 53–69 anunciado.
- **Corrección específica:** convertir los eventos HN de **1–4 en silencios**; el motor permanece en cuerdas, bajo y síntesis. HN entra en **5–8 una octava abajo**, con registro resultante 50–64, apto para mp–mf. Las respuestas de FL/OB continúan solo en los huecos previstos.

## I11 — II, cc. 69–72 — `II_retrans_69_72`

- **Causa:** `02` dice «trompas y maderas agudas por relevos»; `03` dice V1 PERF y HN. La línea llega a **C♯6 = 85**: viable para V1/FL, imposible para HN, y un punto por encima del rango V1 67–84 impreso en la fila.
- **Corrección específica:** asignar la línea completa a **V1 PERF**, con FL/OB en respuestas separadas; HN solo sostiene notas de A7 entre 53–72. Actualizar el lead de `02` y el rango de V1 a **67–85**. No repartir notas individuales a HN dentro del tresillo.

## I12 — II 89, III 63 y IV 9–12/76 — avisos prácticos no incluidos en los bloqueantes

- **Causa:** VC recibe F5 = 77 en II 89, un punto por encima de su práctico y del máximo 76 impreso. VC recibe G5 = 79 en III 63, dentro del rango completo pero fuera del práctico y del 52–69 previsto. HN llega a D5 = 74 en IV 12, dentro de su rango completo pero en el límite práctico, por encima del 48–67 anunciado y en un contexto p–mp poco idiomático para esa zona. OB puede recibir E6 = 88 en IV 76 si dobla el final de la frase, fuera de su práctico 86.
- **Corrección específica:** en II 89, dar el fragmento agudo a **VA** y dejar VC en la línea grave. En III 61–64, mantener la línea en **OB a2**, cuyos silencios de 58/60/62 permiten respirar, y dejar VC solo en el bajo; no subir G5 a VC y actualizar el rango impreso de OB a 62–79. En IV 9–12, bajar **toda la llamada HN una octava**, con registro resultante 50–62 y descanso posterior intacto. En IV 76, asignar E6 solo a **V1/FL** y retirar OB o bajar su doblaje una octava.

## I13 — II 95–96, III 1–8 y IV 9–12 — falsos solistas de sección

- **Causa:** `00/02` hablan de «trompa sola», «cello solista» y «trompa sola», mientras `03` asigna HN a6 o VC de sección y reconoce que no son solos. Bajar CC1 no convierte seis trompas o una sección de cellos en un instrumento solista.
- **Corrección específica:** para la plantilla base, cambiar la terminología a **«una sola línea de HN a6»** en II 95–96 y IV 9–12 y **«una línea de VC Long CS»** en III 1–8. Someter esa limitación a escucha humana. Si la intimidad exige un solo real, hay que incorporar y capturar un patch solista antes de MIDI; no fingirlo ni renombrar otro patch.

## I14 — III, cc. 25–36 — clarinete bajo frente a CL a2

- **Causa:** `00/02` asignan clarinete bajo; `03` sustituye por CL a2 y advierte que el Bass Clarinet no está incluido ni confirmado. El timbre y la identidad de pista no son los mismos. Además, la fila anuncia CL 50–65, pero la línea llega a Bb4 = 70 en 34–35.
- **Corrección específica:** adoptar la solución económica ya escrita en `03`: **CL a2 en 33–36**, con las alturas actuales, cambiar `00/02` para no llamarlo clarinete bajo y corregir la zona impresa a **50–70**, dentro del rango práctico real. Si dirección considera indispensable el timbre grave real, confirmar/cargar ese patch antes de escribir.

## I15 — III 17–24 y IV 9–36 — asignación de motivos y respiraciones

- **Causa:** en III 23, M1 invertido aparece dentro de una frase cuyo lead es violas/oboe, pero `03` lo entrega a V1 PERF. En IV 17–20, `02` dice trompa/cuerdas y `03` V1/CL. En IV 21–36, `02` presenta violines y oboe como dirección continua, mientras `03` limita OB a finales seleccionados; las marcas de respiración de 24/28/32 tienen duración cero y no crean aire si OB toda la línea.
- **Corrección específica:** etiquetar por voz: **III 23 M1 invertido = V1 PERF**, M3 = VA/OB. En IV 17–20, **V1 PERF + CL**, con HN solo en fondo ≤74. En IV 21–36, **V1 PERF dirige toda la frase; OB/CL solo responden en los límites**, de modo que los relevos de 24/28/32 sean reales sin cortar la línea de cuerda.

## I16 — II y V — reserva de registro de los clímaxes

- **Causa:** II ya alcanza E6 = 88 en A′, c. 28, y en la reexposición, c. 76, antes del clímax de 81–88, que vuelve al mismo E6 en 86. `03` declara V1 67–84 en A′ y que la subida 79–88 se reserva al pico. En V, E6 = 88 de 12 y D6 = 86 de 20 contradicen el rango V1 62–81 de A y gastan antes de tiempo el registro extremo.
- **Corrección específica:** transponer en V1 **II 25–28 y II 73–76 una octava abajo**; el registro puede crecer después por 77–80 y 81–88. En V, transponer **11–12 y 20 una octava abajo** en V1, manteniendo la ampliación de registro para el gran bloque 49–64. Actualizar los campos `register` y las cifras de `03`. La instrumentación y densidad siguen aportando clímax; esta corrección evita que el registro ya esté gastado.

## I17 — IV, cc. 77–82 — dirección registral del clímax global

- **Causa:** `03` anuncia V1 84–93, pero `IV_climax_M1_aumentado_77_82` está escrito entre A4 y E5 con transposición 0. La capa secundaria M2 llega a D6 y queda por encima de M1, por lo que puede apropiarse perceptivamente de la culminación; tras E6 de 76, M1 además cae una octava.
- **Corrección específica:** fijar la transposición de **M1 aumentado a +12**. V1/FL quedan entre A5 y E6, con D6 en 82; M2 se realiza en las octavas inferiores según B14. Esto mantiene la continuidad desde 76, hace audible la aumentación y cumple la jerarquía M1 > M2 sin subir faders.

## I18 — III, cc. 9–16 — identidad motívica del recuerdo

- **Causa:** `01` etiqueta la sección como «M3 como recuerdo», pero las notas G–A–D–C–A y los `placements` de `02` realizan explícitamente **M1**, con segunda y cuarta ascendentes. M3 tiene unísono, dos segundas descendentes y silencio; no es lo que está escrito.
- **Corrección específica:** conservar las notas y cambiar la etiqueta de `01` y la descripción de `00` a **«M1 diatónico en Fa como recuerdo»**. La inversión de M1 sigue localizada en 23 y M3 conserva su protagonismo en A/A′ y la crisis. No llamar M3 a esta guitarra para forzar una lectura temática falsa.

---

# 3. Hallazgos MENORES

## M01 — datos de respiración y marcadores de longitud cero

- **Causa:** hay 100 respiraciones con duración positiva; tres no coinciden con un silencio de la propia frase: **I_A c. 12, `beat: 3.5` (0-based; la última corchea)** se describe como respiración dentro de una blanca que sigue sonando; **III_crisis_M2** declara una respiración en 48 aunque la frase termina en 47; **IV_climax_M2** declara otra en 83 aunque la frase termina en 82. Además, **56 marcadores tienen duración cero**: pueden indicar cambio de arco, salida o relevo, pero no una respiración temporal real.
- **Corrección específica:** en I_A, marcar el final de miembro en 12 y situar la respiración real de clarinete en sus silencios de **13–14**, sin acortar E5. Mover las respiraciones de III 48 y IV 83 a los metadatos de sección/placement, donde el silencio o la retirada sí existen. Reclasificar los eventos cero como `articulation`, `handoff` o `exit`; no contarlos como aire en el validador. Los demás silencios positivos sí cubren las duraciones declaradas.

## M02 — V, cc. 14/54 y 34 — descripciones de resolución incorrectas

- **Causa:** `V_A_regreso_2` habla de «La4 de 14» que se resuelve en 54 aunque esa frase abarca 17–24; una resolución en una reaparición análoga no resuelve literalmente la nota anterior. En `V_B`, C5→B4 de 34 sobre C mayor se denomina resolución, pero C es raíz y B es séptima mayor; la auténtica 4–3 C→B sobre G ocurre en 38.
- **Corrección específica:** mover la observación 14→54 a la comparación entre `V_A_regreso_1` y `V_A2_cielo_compartido`, describiéndola como transformación de la reexposición, no como resolución retardada de la misma nota. En 34, ampliar **C5 a una negra** y eliminar B4, conservando E5 en el pulso 3 y la tercera mayor C–E de M3; mantener C5→B4 de 38 como 4–3 real.

## M03 — I 33–34 y IV 90→V 1–2 — textos de enlace y color

- **Causa:** `03` dice que SYN entra en I 33 «con Mi mayor», pero Mi mayor aparece en 34; en 33 suena Sol. La liberación de IV dice que A7 de 90 resuelve a «Re mayor de V 1», mientras V 1 es D5 y la tercera F♯ entra en V 2.
- **Corrección específica:** escribir **«SYN entra en I 33 sobre Sol como anticipación tímbrica; el color E mayor se revela en 34»**, sin mover la ventana 33–36. Escribir **«A7 de IV 90 resuelve a D5 en V 1; D major queda completo en V 2»**. `01-armonia` ya contiene esta segunda precisión.

## M04 — I 34, III 17 y V 5/29–40/69–72 — zonas impresas que no coinciden con las notas

- **Causa:** son desajustes de documentación, no errores de rango instrumental: I 34 asigna a V1 **G♯5 = 80** aunque la fila dice 62–79; III 17 asigna a VA **A4 = 69** aunque la fila dice 50–67; V 5 llega a **B5 = 83** en FL aunque la introducción declara 67–79; V 29–40 alcanza **G5 = 79** aunque B declara 55–76; V 69–72 alcanza **G5 = 79** en V1 aunque la coda declara 62–74.
- **Corrección específica:** actualizar las zonas de `03` a **I 25–36 V1 62–80; III 17–24 VA 50–69; V 1–8 FL 67–83; V 25–40 dirección 55–79; V 65–72 V1 62–79**. No hace falta cambiar alturas: todas permanecen dentro del rango práctico del instrumento asignado.

---

# 4. Inventario exhaustivo de `harmonyGuide` frente a `01-armonia`

Se compararon semánticamente raíz, bajo y clases de altura con `parseChord`, traduciendo nombres españoles a la sintaxis inglesa solo para el análisis. Hay **47 compases con diferencias**, agrupados aquí sin omisiones. La notación de cada celda es `guía ≠ 01`.

| Movimiento / frase | Diferencias | Hallazgo |
|---|---|---|
| I `I_Aprima_respuesta` | 21 `Em ≠ Emadd9/D` | I02 |
| I `I_B_orquesta_29_36` | 30 `C ≠ Bm`; 31 `D7 ≠ C`; 32 `G ≠ D7` | B01 |
| I `I_desarrollo_37_44` | 37 `D5 ≠ C/D`; 38 `D5 ≠ G/D`; 40 `C/D ≠ G/D`; 41 `G/D ≠ C/D` | I03 |
| II `II_A_periodo_2` | 18 `C ≠ G`; 19 `D/F# ≠ C`; 20 `A ≠ A7`; 22 `G ≠ Em7/G`; 23 `Em/G ≠ D/A` | B02 |
| II `II_Aprima_colectiva` | 29 `C ≠ D`; 30 `Cadd9 ≠ C`; 31 `C/G ≠ G`; 32 `C ≠ A7`; 34 `G ≠ Bm`; 35 `D/F# ≠ G`; 36 `A ≠ A7` | B03–B04 |
| II `II_B_paisaje` | 43 `C ≠ D7`; 44 `D7 ≠ G`; 46 `C ≠ Em`; 51 `C ≠ Em7`; 52 `A7 ≠ F#7`; 53 `D ≠ Bm` | B05 |
| II `II_desarrollo_obstaculo` | 57 `D5 ≠ D`; 58 `D con color Bm ≠ G/D`; 59 `D5 ≠ C/D`; 60 `D5 ≠ D`; 63 `Bb ≠ Gm`; 66 `C/Gm ≠ Bb/C`; 67 `Gm/A7 ≠ Gm/C`; 68 `A7/A7 ≠ Gm/A7` | B06–B07 |
| II `II_A2_afirmacion` | 76 `A ≠ A7` | I04 |
| III `III_recuerdo_guitarra_9_12` | 9 `F ≠ F6` | I04 |
| III `III_crisis_aumentada_37_44` | 41 `Eb ≠ Ebmaj7add9` | I04 |
| III `III_eleccion_57_64` | 58 `Gm9 ≠ Eb/D`; 59 `Eb/D ≠ Asus4`; 60 `Eb/D ≠ A7b9`; 61 `Asus4 ≠ Gm9`; 62 `Asus4 ≠ Eb/D`; 63 `A7b9 ≠ Asus4` | B09 |
| V `V_A_regreso_2` | 22 `Em/G ≠ Em7/G`; 23 `A7 ≠ D/A` | I04 |
| V `V_B_hogar_abierto` | 37 `Em ≠ Emadd9/D` | I04 |
| V `V_A2_cielo_compartido` | 52 `A ≠ A7` | I04 |

**IV no presenta diferencias de `harmonyGuide` frente a `01-armonia`.** Todos los demás compases de las cinco partes coinciden semánticamente una vez normalizados `La(sus)` como `Asus4`, `La7(b9)` como `A7b9` y las inversiones españolas. Las correcciones de B01–B09 prevalecen sobre la tabla si se decide otra versión en dirección: lo bloqueante es que exista una sola versión autorizada y que la melodía se revise contra ella.

---

# 5. Disonancias intencionadas comprobadas y no penalizadas

Estos pasajes no se cuentan como errores porque tienen función y salida audibles en la escritura o en la conducción prevista:

- **M1:** E sobre G como 6→5 en I 10/14/22/50/54, IV 66 y V 10/18/50; la cuarta ascendente y la sexta final abierta forman parte de la identidad autorizada. La sexta no se «corrige» automáticamente a una nota de tríada.
- **M2:** G entre dos A sobre D funciona como vecina inferior; F♯ sobre Em7 en II 15/37/79 y V 15/55/59 es novena breve de paso. El B final se recontextualiza como consonancia en el acorde siguiente en las exposiciones previstas.
- **I 27:** F4 sobre C baja a E4, 4–3 escrito en guitarra. **I 34:** F♯5 es novena breve sobre E y baja a E5; B se conserva como nota común de la mediant cromática.
- **II 18:** C5 sobre G baja a B4. **II 65:** Eb5 sobre Gm baja a D5, 6–5. **II 89–96:** las tensiones de la coda, incluida Bb como ♭9 de A7, se preparan y Bb baja a A antes de la continuidad a III.
- **III 24:** C5 es novena de Bb y baja a Bb4 en el pulso débil, exactamente como declara el final femenino. **III 37–48:** M3 y M2 superpuestos contienen 4–3, novenas y ♭9 dirigidas; en particular D5→C♯5 de 47 y las resoluciones de 48→49 son intencionadas. **III 46:** D5 sobre Eb/D duplica la clase de altura del bajo/maj7 del sonido completo, no se ha tratado erróneamente como una nota ajena aislada.
- **IV 10/18:** Bb→A→G conduce por grado las tensiones de C/E y Bb. **IV 34:** C5 sobre G baja a B4. **IV 46:** C5 baja a Bb4 y después a G4. **IV 50:** D5 sobre Eb asciende a Eb5 como sensible, tal como declara la frase.
- **IV 72:** D5 sobre A baja a C♯5. **IV 77→78:** C5 de M2 sobre G encuentra B4 al cambiar de compás. **IV 81:** C5–B4 realiza 4–3 sobre G antes de C♯ sobre A7; el cruce con el cambio de acorde a mitad de compás se ha tenido en cuenta.
- **V 19 y 24:** F♯ se recontextualiza como tercera de D en 20 o realiza 6–5 a E en 24. **V 36/62/72/74:** D→C♯ resuelve la suspensión sobre dominante. **V 60:** G7 baja a F♯ como 7–6 antes de la subdominante. **V 70:** C natural es la cicatriz ♭VII explícita y su descenso a B conduce hacia G; no se penaliza como Re menor accidental.
- **Silencios expresivos:** I 48, último medio pulso; II 72, última corchea; III 48, pulsos 2–3 sin nuevos eventos. Son decisiones sintácticas, no huecos accidentales. Las notas de las frases no se prolongan por encima de esos cortes en `02`.

La excepción que sí necesita intervención es la novena final de V 68 (I09), junto a las disonancias ya enumeradas en B01–B10, I01 e I05–I08.

---

# 6. Comprobaciones superadas y límites de esta revisión

## Estructura, duraciones y continuidad

- Los cinco movimientos suman **386 compases** y **898,545455 s = 14:58,5**, sin pausas añadidas. Los offsets y los números globales de `01` son consecutivos.
- Las **52 frases** tienen exactamente las duraciones declaradas: 4/4 = 4 qn, 3/4 = 3 qn y 6/8 = 3 qn. Cada compás está cubierto una vez por eventos o silencios; no hay huecos ni solapes internos, ninguna nota cruza una barra y los inicios `bar/beat` coinciden con la suma de duraciones.
- Los `placements` cubren todos los compases. La segunda capa III 45–47 termina antes de 48 deliberadamente; no es una cobertura ausente. Los compases con dos acordes usan pulsos 1 y 3 en II 65–68 y los dos pulsos de negra con puntillo en IV 81.
- Los enlaces armónicos estructurales son correctos: **I 56 A7→II 1 D; II 96 A7b9→III 1 Dm; III 64 A7b9→IV 1 Dm; IV 90 A7→V 1 D5; V 80 D**. Las llegadas de **I 24 (D), II 40 (D), IV 20 (F), IV 82 (D) y V 64/80 (D)** tienen notas objetivo coherentes con sus cadencias.
- Las apariciones de guitarra y síntesis respetan las ventanas generales; el sintetizador no entra en V ni en los clímaxes, y todas las intervenciones de guitarra conservan fondo y bajo orquestales en `03`.

## Guitarra

- Hay **49 notas de guitarra con datos de mástil**. En todas, `afinación[cuerda] + traste = MIDI`, con afinación 6→1 E2–A2–D3–G3–B3–E4 y cuerdas 1–6 en sentido inverso.
- Las posiciones I/V/VII, dedos 1–4 y cuerdas al aire son coherentes; no hay trastes negativos, cuerdas imposibles, saltos >12 semitonos dentro de la misma parte de guitarra ni acordes de bloque ocultos. Los desplazamientos de II 45–46 son rápidos pero físicamente viables a negra = 132.
- Esta validación cubre solo las líneas escritas. **No certifica los arpegios ausentes**, que son B11. Tampoco certifica todavía la ejecución de String Force en Ample; la correspondencia deberá derivar por nota como canal `string−1` y keyswitch de cuerda según el mapa documentado.

## Orquestación

- Fuera de B16–B17, los cambios Long/Spiccato/Marcato/Tremolo descritos están separados temporalmente o usan hosts distintos; las alternativas de arpa/pizzicato no se han contado como técnicas simultáneas.
- La reserva de trompetas, Cuivre, platillo y síntesis es coherente con la curva global. IV 81–82 conserva el máximo de agresividad; V puede culminar por completitud sin superarlo en densidad agresiva.
- Las líneas de I no exceden los rangos prácticos de instrumento; la diferencia puntual entre la zona escrita y la nota de I 34 queda recogida en M04. Los errores de rango detectados en II–V están especificados arriba; no se ha marcado como imposible una nota que sea viable cuando se sigue la asignación corregida a V1/FL.

## Límites

- No hay MIDI, audio, stems, curvas CC ni respuestas de carga que revisar. Por tanto no se afirma que las capturas no confirmadas existan, que las latencias estén medidas, que los keyswitches funcionen en la instalación actual ni que el balance/emoción hayan sido escuchados.
- La validación definitiva de SSO, Ample, timbales, CC1/CC11/CC21, legato y compensaciones exige las pruebas documentales y auditivas posteriores. Esta revisión aprueba únicamente la **base arquitectónica condicionada a las correcciones**, no una producción ya realizable sin ellas.

## Puerta de entrada a programación

1. Unificar primero B01–B10 y actualizar juntos `00/01/02` cuando cambie una altura o acorde.
2. Reasignar registros y técnicas B12–B17 e I10–I17, volviendo a ejecutar la comprobación de todas las notas contra la nueva armonía y los nuevos leads.
3. Escribir y validar los arpegios B11 desde el mástil.
4. Repetir la revisión automática de cobertura, rangos completos/prácticos, resoluciones y técnicas; solo después cargar/capturar patches y programar MIDI.
5. Renderizar por secciones y realizar escucha humana de motivos, cadencias, clímaxes, solistas de sección y balance antes de considerar el álbum terminado.
