# EL ATLAS DE LA ÚLTIMA LUZ
## 07 — Veredicto de carga tras la regeneración

**CARGA AUTORIZADA: no queda ningún bloqueante objetivo en la salida estática.** B01–B04 están resueltos como impedimentos de carga; I01 queda implementado e I03 dispone de puertas activas. La autorización es para una **carga técnica controlada**, siguiendo el orden y las pruebas de hosts de este documento, no para declarar terminado o validado sonoramente el mockup.

**Método y límite.** Se leyeron `out/validation.json`, `out/midi.json`, `out/score-summary.json`, `build.json`, el manifiesto de setup, los módulos nuevos/modificados del generador y el diff del motor. Se contrastaron los informes con los eventos absolutos del MIDI y con una reconstrucción en memoria del generador. No se ejecutó REAPER, no se enviaron comandos y no se editó el generador ni ninguna fuente.

# 1. Cifras verificadas

| Magnitud | Resultado |
|---|---:|
| Bloqueantes objetivos restantes | **0** |
| Checks de `validation.json` | **78/78**, `errors=[]` |
| Advertencias generales | **7**, todas previstas y trasladadas abajo |
| Pruebas del generador | **24/24**, incluidas las 16 regresiones |
| Pruebas estáticas del motor | **24/24** |
| Total de pruebas ejecutadas | **48/48** |
| Estructura | **386 compases, 36 secciones, 898,545455 s = 14:58,5** |
| Plantilla | **21 instrumentos + 6 buses vacíos** |
| Cobertura fuente | **60 temas, 1.496 notas fuente, 1.668 placements realizados** |
| Notas interpretadas | **5.830** |
| Notas de salida, incluidos switches | **6.139** |
| CC en bridge / items | **23.681 / 352** |
| Eventos anticipados reasignados | **283**, `unresolved=[]` |
| Entradas de conducción | **35/35**, con **201 operaciones** y **14 enlaces de bajo** |
| Cortes de aire | **59/59** en **13 frases** |
| Reataques requeridos | **11/11** |

# 2. Verificación de los hallazgos de 06

## B01 — RESUELTO

- La deduplicación anterior a `perform()` elimina **26 eventos**: los **16** previstos y **10** coincidencias equivalentes adicionales.
- La reparación posterior no elimina ninguna nota: `performedRepairs.removed=[]`.
- Comprobación independiente sobre el MIDI final: **0 solapes de igual altura/canal**, **0 onsets idénticos duplicados** y **0 residuales de 0,04 qn** en hosts AT/TIMP.
- Las **16/16 regresiones** pasan y sus notas sobrevivientes respetan la prioridad dirección/bajo/fondo/movimiento/respuesta.

**Precisión documental no bloqueante:** los nombres de las pruebas HN «II 52» y «II 53» conservan el compás donde se observó el solape antiguo. Los ataques nominales deduplicados son **II 53 (G109), F♯3**, e **II 54 (G110), B3**. Con esa normalización, ambos casos coinciden con la salida; no falta ninguna regresión.

## B02 — RESUELTO COMO BLOQUEANTE; calibración legato pendiente

- Hay **13 transiciones internas from→to**, incluidas las seis de I 36, I 44, II 36, IV 90, V 24 y V 68. Ya no se usa `addInternal` para superponer una resolución completa.
- Las 13 tienen origen y destino en la salida; el destino presenta un nuevo ataque cuando corresponde y la duración mínima medida del destino es **0,4883 qn**.
- Ha desaparecido el solape estructural original de 0,45 qn y cualquier riesgo asociado de note-off sobre la misma altura.
- En doce transiciones subsiste un cruce de interpretación de **23–38 ms**, causado por anticipación/humanización entre alturas distintas. El máximo medido es **0,0378 s**. En CL IV 76 no hay cruce, sino **0,305 s** de aire antes de la resolución.

Estos microcruces son compatibles con una transición legato y no constituyen por sí solos un bloqueo objetivo. El coordinador debe confirmar en SSO que producen el legato previsto, sin duplicar la nota ni ensuciar la suspensión. El check B02 evalúa posiciones nominales; su texto «sin solape» no debe interpretarse como cero cruce físico después de `perform()`.

## B03 — RESUELTO

Se verificaron los **59 cortes** directamente sobre `midi.json`, convirtiendo las posiciones a segundos según el mapa de tempo:

| Resultado | Cifra |
|---|---:|
| Cortes CL / HN | **33 / 26** |
| Frases cubiertas | **13/13** |
| Hueco efectivo mínimo | **0,190 s** |
| Hueco efectivo máximo | **2,008 s** |
| Huecos por debajo de 0,15 s | **0** |
| Intrusiones de la misma sección | **0** |
| Cortes con armonía y bajo cubiertos por otras pistas | **59/59** |

El único corte desplazado es **CL IV 76 (G292)**: se adelanta dentro del compás para dejar libre la resolución dirigida; su hueco real es **0,305 s**. Ninguna de las 13 frases originales de CL/HN queda en el lint de aire.

**Error menor de unidades en el resumen:** `score-summary.revision06.B03.minimumEffectiveGapSeconds = 0,418407…` contiene realmente **negras**, no segundos. El mínimo temporal correcto es **0,190 s**. No cambia el veredicto porque la medición independiente sí supera 0,15 s; debe corregirse la etiqueta/conversión en una futura edición del generador, no las notas.

## B04 — RESUELTO

- Las **35/35 entradas** de `01.voiceLeading` tienen operaciones concretas y superadas; ninguna depende de un flag sin contenido.
- Las **201 operaciones** tienen origen y destino localizables en el MIDI. Los doce microcruces internos ya quedan clasificados en B02.
- Los **14 enlaces de bajo** producen **28/28 puntos** correctos en altura y tiempo.
- Las **32 configuraciones críticas** producen **64/64 puntos origen/destino** con el conjunto exacto de alturas esperado, sin notas adicionales en el host comprobado.
- Se verifican, entre otros, I 23→24, II 39→40, II 96→III 1, III 20→21, III 28→29, III 64→IV 1, IV 48→49, IV 81→82, V 28→29, V 62→63, V 74→75 y V 79→80.

**Cierre final:** en V 80, V2 contiene D4/F♯4, VA mantiene A3, CL/BSN realizan F♯4/F♯3, el bajo llega a D y las melodías terminan en D5/D4. El acorde es D completo, sin fade ni epílogo, y la llegada realiza la conducción prescrita.

## I01 — RESUELTO; arcos largos restantes revisados

- Están presentes los **11/11 reataques** requeridos: I 5; I 39/41/43; III 51/53/55; V 41/43/45/47, con las familias previstas en cada punto.
- Las cuatro ventanas de unidad formal respetan sus límites de duración; duración de nota y duración agregada de frase se evalúan por separado.
- Las notas individuales de cuerda ≥8 s bajan de **23 a 15**. La máxima baja de **23,98 s a 12,00 s**.
- Las 15 restantes corresponden a pedales o notas comunes revisados, no a las fusiones que cruzaban los puntos corregidos. El máximo actual es A de VC/BSN en III 61–64, sobre dos unidades Asus4→A7♭9; no falta allí un reataque exigido por 06.

La naturalidad de esos arcos se escuchará, pero su duración no es ya un incumplimiento objetivo de las unidades escritas.

## I03 — PUERTAS OPERATIVAS; tres precisiones de diagnóstico no bloqueantes

Las nuevas reglas forman parte del estado de validación y las 48 pruebas pasan. Quedan tres mejoras de reporte, sin efecto sobre los eventos:

1. Convertir a segundos o renombrar el campo `minimumEffectiveGapSeconds`, como se detalla en B03.
2. Etiquetar B02 como validación nominal y conservar junto a ella la medición post-`perform()` de los microcruces legato.
3. Actualizar los dos nombres HN de regresión para reflejar ataque nominal II 53/54, conservando una nota que explique el compás del antiguo solape.

# 3. Conservación, silencios y búsqueda de nuevos bloqueantes

## Placements y duraciones

- **1.496/1.496 notas fuente** tienen al menos un placement; el ledger contiene **1.668** asignaciones y ninguna discrepancia de altura, transposición, compás, beat o duración fuente.
- Después de interpretar y fusionar: **0 placements perdidos** y **0 cambios de altura** en notas con procedencia.
- Solo cambia la duración nominal de **4 notas**, todas autorizadas por B03:
  - II 56, HN A3: **2→1,5 qn**.
  - IV 51, HN E4: **1→0,5 qn**.
  - IV 60, CL A4: **1→0,5 qn**.
  - IV 68, CL A4: **1→0,5 qn**.

## Guitarra

**194 notas + 194 String Force + 1 Sustain**, con **0 solapes en la misma cuerda**. Los arpegios conservan **32/64/48** notas en I/II/IV; las 194 entradas GTR del ledger y el MIDI coinciden. R01 mantiene **0** notas VC en II 45–46.

## Silencios

- **12/12 ventanas de aire real** carecen tanto de onsets como de notas que las atraviesen: I OB 18; II TPT 85; III CL 34; IV FL 80; V TPT 52/54/56/60/61/76/79 y V FL/OB 76.
- I 48, II 72 y III 48 contienen **0 nuevos onsets** en sus ventanas estructurales. La cola audible de III 48 depende del release y se comprueba en host/escucha; no se presupone validada.

## Integridad técnica y nuevos choques

- **0 notas fuera de rango**, **0 eventos negativos**, **0 notas fuera de sus items**, **0 conflictos de CC simultáneos con valores distintos** y **0 técnicas incompatibles** señaladas por las puertas.
- El lint baja de 38 a **24**: 23 avisos de cuerda y el conocido de TPT; no queda ninguno de CL/HN. No se añaden cortes automáticos a ostinatos o melodías por estos avisos.
- Los choques aparecen ahora en **77 compases y 220 pares**: hay 10 compases nuevos y desaparece G332. La revisión por acorde nominal, rol, registro y compensación de latencia no encuentra otro bloqueo. Los nuevos corresponden a suspensiones previstas —incluidas I 8 y II 34—, ♭9, maj7, extensiones o anticipaciones al compás siguiente.
- La única advertencia grave adicional es **III 26 (G178): HN G2 contra CB E♭2**, cuatro semitonos bajo MIDI 45. No supera la regla de error objetivo; requiere escucha de claridad.

# 4. Pruebas obligatorias del coordinador en hosts — NO realizadas aquí

Estas pruebas pertenecen a la carga técnica autorizada. No se marcan como superadas ni se sustituyen por escucha del master.

## I02 — SSO / Kontakt, antes de cargar el MIDI

1. Cargar el build y confirmar que los patches no están vacíos.
2. **Guardar o seleccionar Long CS en V2/VA y Long en VC/CB**, o pasar una prueba same-tick que demuestre que el keyswitch inicial procesa antes la primera nota. No anticipar ni mover el downbeat.
3. Confirmar la articulación iluminada y la primera nota de los cuatro hosts.
4. Al cargar los MIDI, comprobar keyswitches, note-offs, latencias y los microcruces legato de 23–38 ms descritos en B02.

## TIMP — antes del render

- Probar la correspondencia **D=50, A=57, G=55** y su octava real. El mapa sigue siendo provisional.
- No fijar alturas definitivas ni transponer automáticamente si la prueba falla; detener ese flujo y corregir el mapa.

## ReaSynth — antes del render

1. Ejecutar primero `setup/syn-inspect-params.json` e identificar los parámetros reales.
2. Aplicar `setup/syn-add-dc-conditional.json` **solo si Pulse Width ≠ 0,5**.
3. Identificar el parámetro de filtro antes de programar III 49–52 y IV 61–64; no inventar su nombre.
4. Confirmar nivel, ausencia de graves añadidos y que SYN no recibe CC de SSO.

## Orden operativo

Seguir `out/setup/manifest.json`: build, ajustes GTR, comandos MIDI, guardado y render. Insertar la selección/prueba I02 **antes de los comandos MIDI** y completar TIMP/ReaSynth antes del render. Comprobar la respuesta de cada comando; ninguno ha sido enviado durante esta revisión.

# 5. Escucha humana pendiente

La carga autorizada no demuestra calidad sonora. Después de las pruebas técnicas:

1. Renderizar por secciones y revisar stems, balance, inteligibilidad temática, legato y respiración percibida.
2. Escuchar los microcruces B02, la suspensión de I 8, los segundos graves ya clasificados en III 34/42/59–60 y el nuevo G2/E♭2 de III 26.
3. Revisar la naturalidad de las 15 notas largas restantes y la cola real de III 48.
4. Comprobar timbre de sección VC/HN, guitarra frente a cuerda, jerarquía M1/M2, mayor agresividad de IV frente a V y decaimiento natural de V 80.

# 6. Decisión final

**CARGA AUTORIZADA: 0 bloqueantes objetivos.** Las correcciones musicales y de salida solicitadas están presentes y no se ha perdido cobertura. I02, TIMP y ReaSynth quedan como pruebas técnicas obligatorias del coordinador; la escucha humana y la calidad del mockup permanecen pendientes. Si una prueba de host falla, se detiene esa carga/render y se corrige la configuración correspondiente sin reinterpretarla como un fallo ya aprobado de esta revisión.
