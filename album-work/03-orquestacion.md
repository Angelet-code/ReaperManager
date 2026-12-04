# EL ATLAS DE LA ÚLTIMA LUZ
## 03 — Orquestación, idiomática y plantilla SSO

**Estado:** realización corregida y unificada con `01-armonia.json`, `02-melodias.json`, `04-revision-previa.md` y **R01–R05 de `05-revision-integrada.md`**. Estas últimas quedan especificadas como correcciones obligatorias de realización; su inclusión aquí no afirma una edición de las fuentes JSON. No contiene MIDI ni implica acciones realizadas sobre REAPER.  
**Ámbito:** cinco movimientos, **386 compases**, sin añadir pausas ni compases de separación.  
**Jerarquía:** Spitfire Symphony Orchestra domina; Ample Guitar L y un único sintetizador soportado quedan subordinados y solo aparecen en los compases cerrados por `00-direccion.md`.

---

# 1. Decisiones rectoras

1. **Seis funciones explícitas por sección:** dirección, respuesta/contramelodía, movimiento, fondo, bajo y transición. Una misma parte puede cubrir dos funciones; «sin ostinato» no significa «sin continuidad».
2. **Como máximo dos elementos en primer plano.** La contramelodía se separa por ritmo, registro o timbre antes que por volumen. Nada de doblar todas las líneas por defecto.
3. **La orquesta no está siempre llena.** Hay familias en reposo, colores puros, texturas de cámara y reducciones reales después de los clímaxes.
4. **Reserva de metal brillante:** trompetas únicamente en **II 81–88, IV 77–82, V 49–64 y V 73–78/80**. No se usa la opción de trompetas interiores en III: la crisis pertenece a cuerdas, maderas y trompas.
5. **Clímax global IV 77–82:** trompetas desde 77; máxima amplitud, brillo y percusión en **81–82**. El V llega a un tutti amplio, pero sin cuivre y con menor agresividad.
6. **Silencios inviolables:** I 48, último medio pulso; II 72, última corchea; III 48, pulsos 2 y 3 sin nuevos eventos. En III 48, las capas melódicas no reciben notas en todo el compás; solo queda la cola natural ya producida. No se rellenan ni se prolongan con compases adicionales.
7. **Continuidad entre movimientos:** I 56 → II 1, II 96 → III 1 y III 64 → IV 1 resuelven directamente. IV 90 A7 resuelve a **D5 en V 1** y D major queda completo en **V 2**. El acorde de V 80 decae de forma natural, sin fade ni cola electrónica.
8. **Disonancias y ornamento:** toda extensión vive en una voz interior salvo que sea el gesto principal; ningún run, trino, rips, fall, glissando, armónico, ligado o vibrato se añade automáticamente.

## Abreviaturas

- **Cuerdas:** V1, V2, VA, VC, CB = Violins 1/2, Violas, Celli, Basses.
- **Maderas:** FL, OB, CL, BSN = Flutes a2, Oboes a2, Clarinets a2, Bassoons a2; `FL SOLO` es el Total Performance capturado.
- **Metal:** HN, TPT, TRB, TBA = Horns a6, Trumpets a2, Tenor Trombones a2, Tuba Solo.
- **Otros:** TIMP, CYM, HARP, CEL, GTR, SYN = timbales, platillo suspendido, arpa, celeste, guitarra y sintetizador.
- **Rangos:** números MIDI, con **C4 = 60** y alturas sonantes de concierto. En `02`, `transposition` se aplica al **bloque completo**, nunca a notas aisladas; las zonas impresas aquí ya incluyen esa operación. La transposición de instrumentos en partes impresas es una cuestión posterior de notación. Ample usa su propia nomenclatura **C3 = 60**.
- **Técnicas:** se escriben con el nombre real del patch; `Long CS` es la variante con sordina. No se presupone que «una línea en un patch a2/a6» equivalga a un solista.

---

# 2. Arquitectura económica de pistas y routing

## 2.1. No se presupone una fusión long/short

El perfil SSO menciona un módulo de fusión del álbum, pero **no se localizó `album-work/lib/sso.mjs` ni otro mecanismo equivalente** al revisar el workspace. Por tanto:

- Cada item pertenece a **una sola articulación**.
- No se fusionan items long y short dentro de una pista mediante un comportamiento imaginado.
- Las fuentes MIDI se separan por técnica y se envían a la instancia correspondiente.
- Un cambio de articulación se escribe con el keyswitch real, sin CC32 ni UACC salvo que el patch se reconfigure deliberadamente y se documente.

## 2.2. Una instancia All techniques por sección, no una por item

Para cada sección All techniques:

1. La **pista host** contiene Kontakt y el patch; no contiene items MIDI.
2. Las **pistas fuente** no contienen instrumentos: portan items separados por articulación y envían MIDI al host en el mismo canal.
3. El host solo puede tener **una articulación activa a la vez**. Puede tocar acordes o divisi si todos usan la misma articulación; no puede sostener un `Long` y un `Pizzicato`/`Tremolo` simultáneos.
4. La nota anterior termina antes del keyswitch de la técnica siguiente. La reverberación natural puede quedar, pero no se solapan notas que exijan técnicas distintas.
5. La orquestación de este documento evita esas coincidencias reasignando la función a otra sección. Una segunda instancia solo se justificaría si una revisión posterior exige simultaneidad real o un tratamiento de audio independiente; no forma parte de la base.
6. Las carpetas de familia son **buses vacíos**, sin instrumento ni items. El host no se convierte en padre de carpeta para recibir MIDI; se usa routing MIDI explícito.

Nomenclatura de fuentes: `V2 AT / LONG`, `V2 AT / CS`, `V2 AT / SPICC`, `V2 AT / PIZZ`, etc. La tabla de articulaciones define qué fuentes hacen falta. Estas pistas MIDI adicionales **no duplican el número de instrumentos ni de instancias Kontakt**.

## 2.3. Performance, solo donde hay base documental y captura

- `V1 PERF`: una sola línea monofónica; legato por solape. Cuando dirige, `V1 AT` no dobla la misma línea.
- `FL SOLO TP`: una sola línea; sin keyswitches; legato por solape.
- No se usan `Celli - Performance` ni `Horns a2 - Performance`: aparecen en el perfil, pero su captura no consta y no son necesarios para esta plantilla.
- Tampoco se añade `Solo Cello - Performance`. En III 1–8 se usa una línea de VC con sordina; si se exige un cello solista real, queda como limitación, no como una captura fingida.

---

# 3. Registro, resistencia y respiración

## 3.1. Rangos prácticos de trabajo

Son límites de escritura, más restrictivos que las teclas azules cuando corresponde. Salir de ellos exige una razón y una revisión específica.

| Sección | Rango práctico MIDI | Regla de trabajo |
|---|---:|---|
| V1 | 55–93 | Guardar 85–93 para los picos; no gastar la octava alta en la primera exposición. |
| V2 | 55–91 | Fondo, respuesta y octava inferior; no doblar V1 al unísono por rutina. |
| VA | 48–84 | Voz intermedia o dirección cálida; si cruza sobre violines, estos se aclaran. |
| VC | 36–76 | Cantabile en 57–69; bajo en su octava propia, sin convertirlo en copia permanente de CB. |
| CB | 28–50 como límite ordinario | El perfil admite 24–54, pero no se presupone extensión de cuatro cuerdas por debajo de Mi1 = 28. Nada de figuras rápidas graves. |
| FL a2 | 62–93 | 60–63 no se refuerza a f; los agudos suaves se revisan para que no sean estridentes. |
| OB a2 | 60–86 | Evitar el fondo del rango a pp; una línea a2 no se presenta como oboe solista. |
| CL a2 | 50–86 | Registro grave útil en III; sin vibrato CC21 en este perfil. |
| BSN a2 | 36–70 | Apoyo de bajo y respuesta; evitar notas extremas a pp y carreras graves. |
| HN a6 | 41–74 | Zona habitual 48–72; por encima de 72, máximo cuatro compases y descanso posterior. Un patch a6 ya tiene gran peso. |
| TPT a2 | 55–81 | Por encima de 79, máximo cuatro compases y descanso. No usar agudos a pp. |
| TRB a2 | 40–70 | Registro tenor preferente; sin acordes cerrados graves ni cobertura permanente de las cuerdas. |
| TBA | 28–55 | Fundamental y quintas principalmente; **ninguna nota corta por debajo de Re2 = 38**. |
| GTR | 40–84 en Ample | Rango del plugin; la parte final debe especificar cuerda, traste, posición y digitación, no solo el rango total. |

**Verticalidad grave:** por debajo de MIDI 45, fundamentales, quintas y octavas; evitar intervalos menores de una quinta —nunca menos de una cuarta— y tres o más clases de altura sostenidas. Si CB = VC −12 cae por debajo de 28, se levanta toda la frase o esa frase queda solo en VC; no se pliegan notas sueltas.

## 3.2. Plan de aire y arco

La base ejecutable es `02.breaths`: **duración > 0 = aire real**; duración 0 solo puede ser `articulation`, `handoff` o `exit`, y nunca se computa como respiración. **R02–R03 añaden los silencios reales y obligatorios especificados abajo**; los cambios de pista producen descanso en la parte que sale sin interrumpir la continuidad de otra familia.

| Movimiento | Respiración/relevo vinculado a la realización actual |
|---|---|
| I, negra = 84 | Intro: aire de FL en 2, pulso 4, y reposo durante 4; CL asume 5–8. A: FL 9–10/13–14 y CL 11–12/15–16; E5 de 12 conserva sus dos negras y CL respira realmente durante 13–14. **A′: OB 17–20; en 18, C5 de `beat 3` = 0,5 qn + silencio de 0,5 qn en `beat 3.5`**, produciendo **0,36 s** de aire antes de 19; V1 toma 21–24 y la blanca cadencial de 24 queda intacta. Desarrollo: aire en 38/40/42 y handoff en 44. |
| II, negra = 132 | HN reposa 1–4; A rota HN 9–10/13–14, maderas 11–12/15–16, HN 17–18, V1 19–20 y maderas 21–24. Retransición: V1 tiene aire en 69/70 y salida de una corchea en 72; HN no recibe el tresillo. **TPT 81–88: en 85, A4 de `beats 0–2` se sustituye por silencio de 2 qn = 0,91 s**; se conservan D5 de `beats 2–4` y toda la llegada de 84. La articulación cero de 84 no cuenta como aire. Coda: VA respira al final de 89; VC tiene aire en 90 y salida de su fragmento en 92. |
| III, negra = 60, 3/4 | Se conservan los silencios de M3 en 2/4/6/8 y los de A′ en 18/20/22/24. **CL 33–36: en 34, F4 de `beat 2` = 0,5 qn + silencio de 0,5 qn en `beat 2.5`**, produciendo **0,50 s** de aire; se conservan los demás onsets y A7b9 de 35–36. OB dirige toda 57–64 con aire real en 58/60/62. M2 de HN termina en 47: **48 es metadato de sección, no una respiración interna de esa frase**. |
| IV, 6/8, negra con puntillo = 60 | HN 9–12 −12 y reposo 13–16; aire en 10/14/18. Desarrollo: aire en 39/43/47 y handoff en 52. En 61–64 V1 respira en 62/64; HN no dobla. En 77–82 HN/TPT usan los silencios reales de 78/80. **V1 mantiene M1 +12 en 77–82; FL a2 solo toca 77–79 y 81–82, con 80 completo en reposo y V1 cubriendo 80.** **83 es retirada de sección para HN, no respiración de una frase M2 ya terminada en 82.** |
| V, negra = 100 | HN reposa 11–12 y 15–20; V1 cubre esos huecos. En 41–48 HN reposa 41–42/45 y respira en 46. HN solo toca 51–52, 55–56 y 59–60 dentro de 49–64. **TPT 49–56: silencios de 1 qn en 52 `beat 0` —antes A4— y 54 `beat 0` —antes G4—, 0,60 s cada uno; se conserva el reposo final de 56. TPT 57–64: 1 qn de silencio en 60 `beat 0` —antes A4—, 61 completo = 4 qn de silencio y regreso en 62; D5 sigue en 63–64. TPT 73–80: 1 qn de silencio en 76 `beat 0` —antes B4—, conservando D5–F♯5–B4 posteriores, reposo 79 y D5 de 80.** **V1 conserva toda la coda; FL/OB tocan 73–75, reposan 76 completo y vuelven en 77.** V1/maderas y HN continúan en 79 según el plan. |

**Ninguna línea continua de viento o metal debe superar aproximadamente 8 s sin pausa o relevo.** Las sustituciones por silencio se limitan a las notas de reducción y a los `beats` explícitamente autorizados por R02–R03; no cambian las líneas principales de V1/FL ni las cadencias. No se inventan marcadores de duración cero para simular aire.

- En legato de vientos, reservar aproximadamente **120–220 ms** según tempo y carácter; no acortar la última nota estructural de la melodía para fabricar la pausa.
- Los cambios de arco se escriben en los límites de frase o mediante la transición bowed de Performance. No se introduce un hueco donde deba oírse un arco ligado.
- Los crescendos añaden instrumentos u octavas cada 2–4 compases; ninguna subida importante depende solo de CC1.

---

# 4. Articulaciones SSO y keyswitches reales

**Convención común All techniques:** keyswitch con enclavamiento desde C−2 = MIDI 0, según el orden leído en cada patch. Escribir el keyswitch **0,05 tiempos de negra antes** de la primera nota afectada, duración **0,10 negras**, velocity **100**, mismo canal, solo cuando cambia la articulación. No enviar dos a la vez. Al reproducir desde mitad de un pasaje, empezar antes del último keyswitch para que Kontakt lo reciba.

La siguiente tabla limita el vocabulario del álbum a articulaciones documentadas/leídas. Los números son **notas MIDI**, no valores UACC.

| Host | Articulaciones autorizadas y keyswitch MIDI | Uso y límite |
|---|---|---|
| V1 AT | `Long` 0; `Long CS` 1; `Marcato Attack` 7; `Spiccato` 8; `Pizzicato` 15 | Fondo, divisi, ataques, motor y sustitución puntual de arpa. La melodía monofónica principal usa V1 PERF cuando convenga. |
| V2 AT | `Long` 0; `Long CS` 1; `Marcato Attack` 6; `Spiccato` 7; `Pizzicato` 14; `Tremolo` 21 | Tremolo solo en III 37–44; pizzicato en retiradas o sustitución puntual de arpa. |
| VA AT | `Long` 0; `Long CS` 1; `Marcato Attack` 6; `Spiccato` 7; `Pizzicato` 14; `Tremolo` 21 | Movimiento, dirección interior y crisis; no simultanear dos técnicas en el mismo host. |
| VC AT | `Long` 0; `Long CS` 1; `Spiccato` 7 | Cantabile, bajo tenuto y motor. No se presupone legato Performance. |
| CB AT | `Long` 0; `Spiccato` 5; `Pizzicato` 11 | Pedales, fundamentales y ataques espaciados; sin ostinatos rápidos graves. |
| FL a2 AT | `Long` 0; `Marcato` 6; `Tenuto` 7; `Staccato` 8 | Respuestas, octavas de tutti y soldaduras modales. Sin flutter, armónicos ni overblown no escritos. |
| OB a2 AT | `Long` 0; `Marcato` 2; `Staccato` 3 | Recuerdo, respuesta y líneas independientes. Sin trinos automáticos. |
| CL a2 AT | `Long` 0; `Tenuto` 3; `Staccato` 4 | Respuestas cálidas, registro grave en III y B lírico del V. |
| BSN a2 AT | `Long` 0; `Tenuto` 4; `Staccato` 5 | Bajo de madera, enlace con VC y fragmentos de M3. |
| HN a6 AT | `Long` 0; `Long Cuivre` 1; `Marcato` 2; `Tenuto` 3; `Staccato` 4 | `Cuivre` únicamente IV 81–82. Sin rips, falls ni multitongue. |
| TPT a2 AT | `Long` 0; `Marcato` 2; `Tenuto` 3 | Solo en las ventanas reservadas. Sin muted, Mariachi, trinos, rips ni falls. |
| TRB a2 AT | `Long` 0; `Long Cuivre` 1; `Marcato` 2; `Tenuto` 3 | Peso en llegadas; `Cuivre` únicamente IV 81–82. FX Glissandi excluido. |
| TBA AT | `Long` 0; `Marcato` 2; `Tenuto` 3 | Bajo estructural; sin staccato grave ni efectos. |
| TIMP | `hit` 0; `roll` 2; `swell mf` 4; `swell f` 5 | Golpes por velocity; CC1 en rolls/swells. No se necesita `muted` en el plan base. |

### Performance y Total Performance

- **V1 PERF:** primera nota 6–9 para entrada suave o 40–80 para ataque articulado; ligados 40–80, con saltos lentos normalmente 34–50 para permanecer en fingered; cambio de arco 90–110 solo donde se escriba. **Nunca bajar un ligado humanizado por debajo de 20:** 1–19 es portamento y este plan no lo solicita.
- **FL SOLO TP:** ataque 5–9 tenuto o 40–100 con lengua; ligados 40–80 y ligado con lengua 90–115. No superar 120 salvo overblown expreso, que no se usa. Sin keyswitches.
- **Solape inicial:** 60 ms en V1 PERF según perfil; en FL SOLO, comenzar la prueba con 30–50 ms. Un hueco produce reataque; no usar solapes para crear portamentos no escritos.

### Arpa, celeste y platillo

- **HARP:** únicamente `SSO - Harp - Normale`; velocity y CC64. CC64 abajo para dejar resonar arpegios; arriba y longitud controlada cuando deban apagarse. No se automatizan CC40–46 hasta leer en la UI la correspondencia real de pedales. Sin `Slid`, `Flageolet`, bisbigliando ni glissandi genéricos.
- **CEL:** únicamente `SSO - Celeste`, notas aisladas por velocity en p–mf. No hay keyswitches documentados en las fuentes revisadas; no inventarlos. Nunca en ff.
- **CYM:** `Symphony Series - Cymbal 1`; keyswitch 36 = hard, 38 = soft; notas 48/50 = golpe largo, 52/53 = choke, 55 = roll con CC1, 57 = crescendo grabado. El plan usa soft roll/swell en V 47–49 y soft swell + golpe en IV 81–82. Todo golpe se marca ring o choke; no se usa choke salvo indicación expresa.

---

# 5. Interpretación MIDI: CC, latencia y balance

## 5.1. Dinámica base y tres niveles de frase

Puntos de partida para SSO, **pendientes de calibración CC1/velocity → dB por patch**. No son una medición ya realizada del álbum.

| Matiz | CC1 en longs | Velocity en shorts | Uso |
|---|---:|---:|---|
| pp | 15–25 | 25–35 | Fondos y ausencia, siempre con dirección audible. |
| p | 30–40 | 40–50 | Exposiciones íntimas y retiradas. |
| mp | 45–55 | 55–65 | Inicio de discurso y respuestas. |
| mf | 60–70 | 70–80 | Tema con cuerpo, sin gastar el clímax. |
| f | 80–90 | 90–100 | Retransiciones y llegadas locales. |
| ff | 100–112 | 105–115 | IV 81–82 y, más contenido, V 61–64. |
| sfz/acento | 115–127 puntual | +15 sobre la figura, dentro del límite | Solo acentos escritos; no como nivel sostenido. |

- **Dentro de la figura:** arpegios y ostinatos respiran hacia su nota superior o centro del compás; no alternar fuerte/flojo mecánicamente ni usar velocity plana.
- **Dentro de la frase:** CC1 sigue contorno, tensión armónica y culminación; un swell largo alcanza el pico hacia 60–70 % de la nota. Las rampas terminan en el downbeat de llegada.
- **Entre secciones:** cambia primero el número de pistas, registro y articulación. Después CC1 completa la trayectoria indicada en las tablas.
- Dibujar curvas lineales suaves; para crescendos sostenidos, aproximadamente un punto por pulso, no escalones. Ningún CC1 permanece plano durante más de ocho compases.

## 5.2. CC11 y CC21

**CC11 — expresión/trim**

- Base orientativa: 100 en pp–p, 105 en mp–mf, 110 en f y 115 en ff.
- No duplicar cada movimiento de CC1. Pequeñas caídas de 5–10 puntos en respiraciones o finales de frase; recuperar antes del ataque siguiente.
- En shorts, fijar CC11 por pasaje, ya que el control dinámico principal es velocity. No activar `CC mapped vel.` por defecto.
- No usar CC11 para ocultar problemas de orquestación ni para crear un fade en V 80. Una caída a niente solo donde esté escrita; no hay ninguna escrita en el acorde final.

**CC21 — vibrato**

| Patch/grupo | Punto de partida | Estado y cautela |
|---|---|---|
| V1 PERF | 30–60 en reposo; 70–100 en culminaciones | Comenzar la sección cerca del 60 % del objetivo, no desde un efecto automático de solista. Confirmar de oído la versión instalada. |
| V1/V2/VA/VC AT | 26–51 en reposo; 60–85 en culminaciones | Deriva de la escala 0,85 del perfil sobre la guía general; son valores A de partida, no una medición independiente. |
| CB AT | 18–36; picos 42–60 | Escala 0,6 del perfil; menos vibrato en el bajo. |
| FL/OB a2 AT | 18–36; picos 42–60 | Escala 0,6 del perfil; revisar que el color no se vuelva inestable. |
| BSN a2 AT | 12–24; picos 28–40 | Escala 0,4 del perfil. |
| CL a2, HN/TPT/TRB/TBA AT | No escribir CC21 | El perfil declara `cc: null`. |
| FL SOLO TP | 10–49 non vibrato; 55–85 poco; 90–127 molto solo si se escribe | **0–9 = flutter tongue: prohibido aparcar el control ahí.** Una rampa parte de 12, nunca de 0. |
| TIMP, HARP, CEL, GTR, SYN | No aplicar el mapa CC21 de SSO | En Ample, CC1 es vibrato, no dinámica de orquesta. En SYN no se presupone ninguna asignación CC. |

## 5.3. Latencias y colocación

**No combinar desplazamiento de notas y negative track delay para la misma compensación.** Primero medir ataque y transición por patch; luego elegir un método. Los valores A son hipótesis de prueba, no latencias confirmadas.

| Patch/tarea | Compensación inicial | Evidencia |
|---|---|---|
| V1 PERF, ataque | 60 ms antes | Ajuste previo de oído; verificar en este álbum. |
| V1 PERF, ligado fingered | 55 ms antes; solape 60 ms | Ajuste previo de oído. No usar el antiguo adelanto de 110 ms. |
| V1 PERF, cambio de arco firme | 15 ms antes | Ajuste previo de oído; el generador aún no lee este campo, por lo que requiere revisión específica. |
| Otros SSO All techniques, ataque long | Empezar la prueba en 50 ms antes; jitter máximo ±8 ms | Valor general A del perfil, no medición por sección. |
| SSO long/TP sin medición | Probar 60–100 ms en ataque y 100–150 ms en ligado | Rango A de la guía; no aplicarlo en lote como si fuera calibrado. |
| SSO shorts | Probar 0–20 ms antes | Rango A; ajustar por articulación. No usar Tightness hasta conocer su CC real. |
| TIMP hit/roll | Empezar en 0–20 ms; alinear el pico del swell con la llegada | A para el ataque; la duración del roll/swell se comprueba con audio. |
| Ample, ataque natural | Start Time 0 ms y notas 45 ms antes | Documentado/medido en Ample. |
| Ample, arpegio delicado | Start Time 20 ms y notas 25 ms antes | Configuración validada previamente de oído. |
| ReaSynth | 0 ms hasta medir | No hay compensación documentada en el perfil. |

El primer punto de expresión debe existir antes del ataque cuando haya margen; la guía SSO propone aproximadamente 120 ms antes como hipótesis. Los keyswitches se mantienen antes del note-on incluso si este se desplaza. **Excepción de inicio:** ninguna nota, keyswitch o controlador se escribe antes del tiempo cero. En I 1 el primer ataque de cuerdas queda en el downbeat sin anticipación de item y FL SOLO entra después de ese downbeat; no se añade un compás de pre-roll.

## 5.4. Balance por rol, sin resolverlo con faders

Las cifras en dB son objetivos de escucha/medición, **no equivalencias fijas de CC**. La escritura, el registro y el ritmo hacen el trabajo principal.

| Rol | Interpretación relativa | Control |
|---|---|---|
| Dirección expuesta | Aproximadamente +5 dB sobre el lecho cuando sea un solo real | CC1 de referencia de la sección; ataque suave o articulado según la frase. |
| Dirección de sección en tutti | Punto de partida validado: alrededor de 4 dB por debajo del lecho total, sin perder inteligibilidad | Darle su mejor registro y reducir primero metal grave/percusión; no subirla hasta cubrir todo. |
| Respuesta/contramelodía | Aproximadamente 3 dB bajo la dirección | Normalmente CC1 −10 a −15 y ritmo/registro distinto; en respuesta alterna puede recuperar el primer plano. |
| Movimiento | Por debajo de dirección; estable sin sonar estático | CC1 −5 a −10 o velocity dentro de la figura; acentos de sintaxis, no cada nota. |
| Fondo | CC1 15–25 por debajo de dirección, con mínimo audible según matiz | CC11 solo como trim leve; retirar notas que compitan en el registro de la melodía. |
| Bajo | Compacto, seco y con menos actividad que las voces superiores | VC+CB/BSN; bajar el lecho grave antes de subir la melodía. Sin bajo de sintetizador. |
| Doblador | Debe añadir definición, peso, color o emoción identificables | CC1 5–15 por debajo de la línea principal; en copias cortas, velocity aproximadamente −10 y humanización independiente. |
| Metal en f/ff | No borrar cuerdas ni maderas | TPT/TRB normalmente 10–20 CC1 por debajo de la referencia de cuerdas/maderas; TRB al unísono del tutti puede necesitar 20–30 menos. HN a6 no se apila con otra línea de trompas para «reforzarlo». |
| Transición | Un gesto con destino, no ruido continuo | Roll/swell/run termina exactamente en la llegada; los potenciadores salen después de cumplir su función. |

---

# 6. Orquestación por secciones

Las curvas dinámicas se corresponden con la tabla CC1/velocity anterior. La armonía autorizada es la versión actual de `01-armonia.json`; las alturas, asignaciones, transposiciones y respiraciones proceden de `02-melodias.json`, con `04-revision-previa.md` integrada y **R01–R05 de `05-revision-integrada.md` aplicadas como realización obligatoria en esta partitura de trabajo**. Los rangos indicados son **sonantes y posteriores a la transposición del bloque**; se documentan con `notes + transposition`, nunca como fuente autónoma para reconstruir alturas. No existe una segunda realización alternativa de las líneas principales.

## I. La costa que no estaba en el mapa — 56 compases

| Cc. / sección | Dirección | Respuesta / contramelodía | Movimiento | Fondo | Bajo | Dinámica, registro y técnica | Entradas, salidas y continuidad |
|---|---|---|---|---|---|---|---|
| 1–8 Introducción | FL SOLO presenta M1 incompleto; CL a2 asume la segunda unidad en 5–8. | CL es la respuesta real, sin fijar una tercera en D5 de 1–4. | En 5–8, VA mueve una voz interior en valores largos; no ostinato. | V2 Long CS y VA Long CS, registro 48–67; V1 y HN en reposo. | VC Long; CB Long solo fundamentales Re/La, sin subgrave añadido. | pp→p; FL 67–76. TP con ligados suaves; cuerdas Long CS/Long, CC21 bajo. | FL respira en 2, pulso 4, y permanece fuera durante 4; CL entra en 5. El handoff de 8 tiene duración cero y no se cuenta como aire. Asus4 de 8 resuelve internamente antes de A. |
| 9–16 A, llamada | **FL SOLO 9–10/13–14; CL a2 11–12/15–16**, sin una tercera asignación melódica. | CL asume los miembros alternos; OB no recibe una cola opcional en 15–16. | VA Long con una nota interior por acorde; arpa no necesaria. | V2 Long y VA Long, por debajo de 67. | VC Long + CB Long ligero; BSN Long solo en 13–16 para apuntar a La. | p→mp; FL 67–79, CL 55–69. Long y ligados; sin ataque corto de impacto. | E5 de 12 conserva sus dos negras: su marca es `articulation`, no respiración. CL respira durante 13–14 y FL toma el relevo. Semicadencia A en 16, sin séptima añadida. |
| 17–24 A′, respuesta | OB a2 dirige 17–20; V1 PERF asume 21–24 y cadencia en D. | V2 Long completa la respuesta de cuerdas; CL a2 responde a OB sin doblarlo al unísono. | VA Long en contramovimiento; ninguna figura nueva. | V2 Long y HN a6 Long interior, no fanfarria. | VC+CB Long; BSN Long solo en la cadencia 23–24. En 21 el bajo es **D de Emadd9/D**. | mp; OB 62–79, V1 67–81. OB Long, V1 fingered; HN Long a CC1 de fondo. | En 18, D5 dura una negra y baja a C5 en el pulso 4 antes de B4 de 19. **Para OB, C5 de `beat 3` se divide en C5 0,5 qn + silencio 0,5 qn en `beat 3.5`**, con **0,36 s** de aire real antes de 19; se conserva la resolución D5→C5 y la blanca cadencial de 24. Handoff OB→V1 tras 20; el aire nuevo se registra como `breath`, no como articulación cero. A7–Dm en 23–24 y continuidad hacia B. |
| 25–36 B, la costa aparece | **GTR L dirige 25–28; V1 PERF entra en 29 y dirige 29–36.** | HN a6 y OB/FL a2 responden por turnos desde 29; GTR no se superpone como segunda dirección a V1. | GTR ejecuta las **32 notas ya escritas** de arpegio en 25–28. HARP Normale, si se usa, queda en 29–36; si se omite, VA Pizzicato con notas espaciadas. | V2 Long; HN Long desde 29. SYN 33–36 es resonancia aguda, no fondo principal. | VC+CB Long mantienen bajo también bajo GTR; BSN Long refuerza 33–36 sin duplicar SYN. | mp→mf; **V1 62–80**, GTR p–mp, HARP 48–76. V1 fingered; VA Pizzicato solo como alternativa de textura. | SYN entra en **33 sobre G** como anticipación tímbrica; **E major se revela en 34**. La armonía es 30 C, 31 D7, 32 G; G queda confirmado en 28–29 y 31–32. B común G–E en 33–34; SYN sale tras 36. |
| 37–44 Desarrollo breve | FL a2 y OB a2 alternan fragmentos de M1 cada dos compases. | CL a2 recoge la sombra de M3; BSN a2 contesta en 41–42. | VA+VC Spiccato ligero; patrón común, sin semicorcheas graves. | V2 Long CS; V1 y HN reposan. En 43–44 HN Long entra como preparación, no clímax. | CB Long mantiene D en 37–42; VC+CB resuelven Em–A7 en 43–44. | p→mp; direcciones 60–79; VA/VC en 43–69. Spiccato con velocity p–mp y curva de dos compases. | Sucesión única 37–42: **C/D, G/D, C/D, G/D, C/D, G/D**. Aire real en 38/40/42; handoff en 44. El pedal no se corta al cambiar de solista. |
| 45–48 Retransición | V1 AT formula tres veces el salto de M1; V2 se suma solo al último. | HN a6 Tenuto sostiene la respuesta y deja hueco al silencio. | **Solo VA Spiccato** en los tres ataques; VC no recibe Spiccato ni una segunda instancia. | V2 Long antes de los ataques y Marcato Attack únicamente en el último ataque; HN Long entre respuestas. | **VC Long CS + CB Long** sobre A durante todo el pasaje; TIMP hit 45/47 y roll que cesa antes del último medio pulso de 48. | mp→f; V1 62–81, HN 48–69. Marcato Attack 7 en V1 y 6 en V2 sin solapar Long; Tenuto HN; VC siempre Long CS. | Hay reposo real en 46 y salida de medio pulso en 48. Cada ataque añade cuerda/trompa, no solo CC1; A7 de 48 llega a 49 sin compás adicional. |
| 49–56 A″ abierto | V1 PERF reexpone M1 en 49–56; en 55–56 deja el salto sin resolución. | HN a6 Long responde; FL/OB a2 contestan M1 sin crear otro motivo. | V2 Long y VA Spiccato hasta 54; VA pasa a Long en 55–56 al retirarse el motor. | CL/BSN Long y V2 Long; sin SYN/GTR/HARP. | VC+CB Long, con BSN Long; fundamentales Re/Sol/Do/La. | f 49–54 → mf 55–56; **V1 67–88**, sin trompetas. V1 fingered/bowed solo en cambio escrito; HN Long, no Cuivre. | TIMP hit 49/53 y roll 53–54; TIMP y movimiento salen antes de 55. Se conserva V1/HN + V2/CL + VC/CB. A7 de 56 continúa a D major de II 1. |

## II. Correr hacia el trueno — 96 compases

| Cc. / sección | Dirección | Respuesta / contramelodía | Movimiento | Fondo | Bajo | Dinámica, registro y técnica | Entradas, salidas y continuidad |
|---|---|---|---|---|---|---|---|
| 1–8 Introducción rítmica | **HN a6 solo 5–8, bloque completo −12**; no hay HN ni cabeza de M2 en 1–4. | FL/OB a2 Staccato responden en los huecos de 5–8. | V2+VA Spiccato; SYN 1–8 duplica únicamente el pulso medio/agudo filtrado. | V1 AT Long CS en acordes abiertos; V1 PERF reposa. | VC Spiccato/Long, CB Pizzicato y BSN Staccato; TIMP hit 1/5. | mp→mf; **HN 50–64 (D3–E4)**, motor 48–72. Shorts por velocity; SYN sin subgrave. | A7 de I resuelve a D en 1. HN respira al final de 7 y mantiene A3 final en 8. SYN sale tras 8; cuerdas y bajo conservan el enlace. |
| 9–24 A, llamada heroica | **HN 9–10/13–14/17–18; V1 PERF 19–20; maderas 11–12/15–16/21–24.** | FL/OB responden en A1; FL/OB/CL asumen 21–24. HN no recibe F5/E5 de 19–20 ni el registro de V1. | V2+VA Spiccato con acento de frase, no riff permanente de semicorcheas. | V1 AT Long salvo cuando V1 PERF dirige; CL/BSN Long cuando no responden. | VC Long + CB Pizzicato/Long; BSN Long apoya dominantes. | mf; **HN 62–74; V1 69–77; maderas 67–79**. HN Long/Tenuto, V1 fingered. | Los handoffs de 12/20 tienen duración cero; el aire procede del cambio de asignación y de los silencios reales de 16/21/24. Armonía única: 17 D, 18 G, 19 C —**F5→E5**—, 20 A7, 21 G, 22 Em7/G, 23 D/A, 24 A7. |
| 25–40 A′ colectiva | V1 PERF lleva M2: **25–28 completo −12; 29–40 en altura base**. V2 AT Long solo refuerza el fondo, sin unísono automático. | HN a6 tiene contramelodía interior independiente, unos 3 dB por debajo; no copia la línea aguda de V1. | VA+VC Spiccato; se amplían octavas por orquestación, no por gastar el registro de V1. | CL/BSN Long; V1 AT reposa mientras V1 PERF dirige. | CB Long/Pizzicato y VC Long cuando no lleva movimiento corto; BSN Long en 37–40. | mf→f en 40; **V1 62–76 en 25–28 (D4–E5); 67–86 en 29–40**; HN ≤74. V1 fingered, motor Spiccato. | 28/32/36/40 son `articulation`/`handoff` de duración cero, no falsas respiraciones. 29–32 = C11–Cadd9–C/G–C; 33 D, 34 G, 35 D/F#, 36 A7; cadencia auténtica 37–40. |
| 41–56 B, paisaje móvil | **CL 41–44; GTR L solo en la respuesta melódica 45–46; VC Long únicamente 47–48, completo −12; FL/OB 49–52; HN 53–56 completo −12.** | GTR conserva su respuesta melódica solo 45–46; **VC no tiene layer melódica en 45–46**, eliminando el unísono redundante. OB/CL responden M1 por turnos sin arrebatar la dirección. | VA Spiccato y las **64 notas ya escritas** de arpegio GTR 41–48; V2 Long sostiene 49–56. | V2/VA mantienen armonía durante 45–48; HN Long solo 53–56; 49–52 queda deliberadamente ligero. | **CB/BSN mantienen el bajo en 45–48**; VC no duplica el bajo cuando entra en 47. | mp→mf; **CL 66–76; GTR 55–67 (G3–G4) en 45–46; VC 58–66 en 47–48; FL/OB 66–79; HN 54–64**. Long/Spiccato; GTR sin Auto Legato. | Aire real de GTR en 45 y handoff tras 48; FL/OB respiran al final de 52. G confirma en 44–45; F#7–Bm solo 47–48; retorno **51 C, 52 A7, 53 D**. GTR sale tras 48 y VC solo realiza su línea de 47–48. |
| 57–68 Desarrollo | FL/OB a2 en octavas llevan M2; V1 PERF presenta M1; CL rompe el patrón al final. | HN a6 Long solo fondo grave, sin doblar las alturas de V1 ni dirigir la secuencia. | V2+VA Spiccato; SYN 57–64 sigue solo el pulso del ostinato, nunca la melodía. | V2 Long cuando no esté en Spiccato; HN Long en acordes abiertos. Sin metal grave adicional. | VC+CB Long/Pizzicato + BSN Long; pedal D 57–60 y conducción a A7 en 65–68. | mf 57–60 → f 65–68; **dirección 62–81**, HN 41–60. Long/Spiccato, sin saltos rápidos en CB. | 57 D, 58 Bm9/D, 59 Dmaj9, 60 D; 63 Gm. En 65–68 hay dos ataques por compás, pulsos 1/3: C/Gm, C/Gm, Gm/A7, **A7/A7**. Aire real al final de 68; SYN sale tras 64. |
| 69–72 Retransición | **V1 PERF realiza toda la línea M2**, incluido el tresillo de 72; no se reparten notas a HN. | FL/OB/CL responden en una capa separada. | V2+VA Spiccato: corcheas hasta 71 y tresillos solo V1 en 72. | BSN/CL Long cuando no responden; **HN solo notas interiores de A7 entre 53–72**. | VC+CB Long + BSN Long sobre A7. | f; **V1 67–85**, HN 53–72. Crescendo por maderas y TIMP, no por HN agudo. | V1 tiene aire real en 69/70. TIMP roll cesa antes de la última corchea de 72; esa salida de 0,5 negras sí es real. V1/HN/VC/CB enlazan con 73. |
| 73–88 A″ y clímax local | **V1 PERF lleva toda M2:** 73–76 completo −12; 77–80 recupera altura base; 81–88 conserva la línea íntegra. | FL/OB/CL responden M1; HN solo contramelodía interior. **TPT a2 ejecuta una reducción independiente**, nunca la melodía de V1. | V2+VA Spiccato 73–80; Marcato Attack selectivo desde 81. | BSN/CL Long y HN Long; cuerdas/maderas separadas por registro. | VC+CB Long + BSN; TRB/TBA Tenuto/Long solo 81–88. | f 73–80 → ff 81–84 → f 85–88; **V1 62–76 / 69–86 / 69–88 por bloques; TPT 67–79**. D6/E6 solo V1; TPT Long/Marcato sin Cuivre. | TPT/TRB/TBA entran 81. V1 tiene aire real al inicio de 85. **En la reducción TPT, A4 de 85, `beats 0–2`, se sustituye por silencio de 2 qn = 0,91 s; se conservan D5 de `beats 2–4` y toda la llegada de 84.** Ese silencio se registra como `breath`; la articulación cero de 84 no es aire. TIMP hit 81/85 y roll 87–88. TPT sale tras 88; A7 final, no tónica. |
| 89–96 Coda rota | **VA Long CS toca el fragmento agudo de 89; VC Long CS dirige 90–94; BSN y una línea de HN a6 realizan 95–96.** M2 pierde su último salto. | No hay OB opcional en 89–92; BSN/HN asumen la dominante final sin presentarse como solistas. | V2 Long CS realiza solo dos notas interiores por unidad en 89–92; sin motor desde 93. | V1/V2 Long CS en divisi; reducción progresiva. | **VC es Long CS en toda la coda, incluidos bajo/divisi; CB y BSN son Long.** No se mezclan Long y Long CS en VC AT. | mf 89 → pp 96; **VA 70–77; VC 64–74; BSN/HN 57–70**. CC21 descendente sin copiar curvas idénticas. | VA respira al final de 89; VC al final de 90 y su fragmento sale en 92. Metal brillante/TRB/TBA/TIMP fuera desde 89. A7b9 de 95–96 resuelve a Dm de III 1. |

## III. El nombre que falta — 64 compases

| Cc. / sección | Dirección | Respuesta / contramelodía | Movimiento | Fondo | Bajo | Dinámica, registro y técnica | Entradas, salidas y continuidad |
|---|---|---|---|---|---|---|---|
| 1–8 A íntimo | **Una línea de VC Long CS** canta M3; no se afirma cello solista. | BSN a2 Long responde solo al final de unidades, nunca dentro del silencio escrito de M3. | Sin ostinato; VA Long CS mueve solo una voz interior en 5–8. | V2+VA Long CS; V1 entra en 5–8 con una sola voz Long CS si la armonía lo necesita. | CB Long muy espaciado + BSN Long; VC conserva la línea, no se duplica a sí mismo. | pp–p; VC 48–67, fondo 43–64. Long CS/Long, CC21 contenido; cambios de arco sin borrar la línea. | A7b9 de II resuelve a Dm en 1. Los silencios de 2/4/6/8 son aire real y quedan libres de respuestas nuevas; fondo y pedal sostienen la continuidad. |
| 9–16 Recuerdo | GTR dirige 9–12; OB a2 13–14 y V1 PERF 15–16 realizan **M1 diatónico en F como recuerdo**, no M3. | OB/V1 conservan la segunda y cuarta de M1; no se añade una respuesta opcional de CL. | VA Long CS en valores uniformes; sin arpa ni pulso electrónico. | V2+VA Long CS durante 9–16, de forma ininterrumpida bajo GTR. | VC+CB Long durante toda la aparición de GTR; BSN Long apoya C7–F entre 12–13. | p→mp; GTR pp–p, OB 62–76, V1 62–74. Long CS y legato por solape en V1. | 9 es **F6**; C7–F confirma la región en 12–13. GTR nunca queda solo y sale tras 12. C7sus4 de 16 realiza su 4–3 interno antes de la salida a Dm. |
| 17–24 A′ rota | **M3: VA Long CS 17–20; OB a2 21–22 y 24.** | **M1 invertido: V1 PERF únicamente en 23**; no se reparte entre CL y V1 ni se cambia la identidad de M3. | Sin motor independiente: cuatro voces reales, entradas y salidas escalonadas. | V2 Long CS; HN a6 Long solo apoyo interior 17–20 y luego reposa. | VC Long + CB Long; BSN Long solo en 23–24 hacia la cadencia engañosa. | p→mp; **VA 50–69; OB 65–72; V1 69–76**. Long CS/Long. | Aire real en 18/20/22 y salida en 24. C5 de 24 baja a Bb4 en pulso débil para el final femenino; VC/CB mantienen la continuidad. |
| 25–36 Desarrollo | VA Long CS 25–28, VC Long 29–32 y **CL a2 Long 33–36** rearman M1 por turnos. | BSN a2 Long reduce M2 a tres notas; HN a6 Long responde en registro grave sin doblar cada entrada. | La propia imitación aporta movimiento; V2 Long CS realiza una sola figura interior por unidad. | V2 Long CS; HN Long con pausas en 28/32/36. | CB Long + BSN Long; cuando VC dirige, CB/BSN asumen por completo el bajo. | mp→mf; VA 60–74; VC 60–76; **CL a2 50–70**, sin llamarlo clarinete bajo; HN 41–60. Long CS/Long. | En 31, M2 es **A4–E5–D5** con silencio en el pulso 3. 26 Ebmaj7; 34 Bbmaj7/D; D4→C4 en 26–27 queda en la misma voz. **CL a2 realiza en 34 F4 de `beat 2` como F4 0,5 qn + silencio 0,5 qn en `beat 2.5`**, con **0,50 s** de `breath` real; se conservan los demás onsets de respuesta y A7b9 de 35–36. CL a2 no es Bass Clarinet; SYN sigue ausente. |
| 37–48 Crisis | V1 PERF aumenta M3 sin transposición; en 45–47 **HN a6 realiza M2 completo −12**, sin último salto. | OB/CL a2 Long responden por relevos; BSN a2 conduce novenas y sensibles sin una nota continua de 12 compases. | V2+VA Tremolo 37–44; en 45–47 pasan a Marcato Attack solo en los ataques escritos. | BSN Long y V2/VA Tremolo hasta 44; HN Long entra únicamente 45–47. Sin TPT ni metal grave. | VC+CB Long + BSN Long; VC/CB no duplican M2. TIMP roll 45–47. | mp 37 → f/ff emocional 47; **V1 62–84 en 37–44 y 73–76 en 45–47; HN 57–69 (A3–A4)**. SYN 37–44 bajo las cuerdas. | 41 Ebmaj7add9 y 42 Bbmaj7/D; A4→G4 al entrar Gm9 de 43. HN descansa 37–44, respira en 46 y termina su frase en 47. **48 es salida/metadato de sección, no respiración de HN**; las capas melódicas no reciben notas en 48 y los pulsos 2–3 no tienen nuevos eventos. |
| 49–56 Ausencia | V1 AT Long CS en divisi ofrece fragmentos de M3; V1 PERF reposa. | Una línea HN a6 solo 49–50; VA Long toma la respuesta 51–56. | Sin ostinato; el pedal y la respuesta interior mantienen continuidad. | V2 Long CS; textura reducida a voces medias, sin percusión. | **VC/CB solo D/A en 49–52**; reataques suaves por unidad. Ninguna voz de acompañamiento dobla F. | pp–p; V1 55–74, fondo 48–67. Long CS/Long; SYN 49–52 solo barrido de filtro que se cierra. | F4 de 50/52 es exclusivamente melódica; F–A en 50 es color de M3 y **F4→E4** alimenta Dmadd9 de 53. 51 es escucha real; SYN sale tras 52 y VA continúa. |
| 57–64 Elección suspendida | **OB a2 Long dirige 57–64 entero**, incluida 61–64; VC no recibe G5 ni la dirección aguda. | CL a2 responde en huecos; HN a6 Long apoya desde 61 sin sustituir a OB. | VA Long en unidades de dos compases, sin ostinato nuevo. | V2 Long CS; HN Long con reposo previo suficiente. | **VC solo bajo** + BSN Long; CB entra 63–64 para A7b9. | p→mf limitado; **OB 62–79**, HN 48–67. Long; CC1 en arco por unidades. | OB respira realmente en 58/60/62; no hay handoff a VC en 61. Armonía: 57–58 Gm9, 59–60 Eb/D, 61–62 Asus4, 63–64 A7b9. D5→C#5 en 62–63; A7b9 resuelve a Dm de IV 1. |

## IV. La herida aprende a arder — 90 compases

| Cc. / sección | Dirección | Respuesta / contramelodía | Movimiento | Fondo | Bajo | Dinámica, registro y técnica | Entradas, salidas y continuidad |
|---|---|---|---|---|---|---|---|
| 1–8 Consecuencia | VC Long CS mantiene M3 original; una segunda ascendente al final anuncia cambio. | BSN a2 Long responde; OB a2 Long realiza únicamente la inversión señalada en 7–8. | VA Long CS con una voz interior por compás; sin pulso electrónico. | V2 Long CS en registro medio; V1/HN/TPT/TRB/TBA reposan. | CB Long en fundamentales, sin subgrave; BSN Long enlaza con VC. | p; VC 48–67, OB 62–72. Long CS/Long, vibrato estrecho. | A7b9 de III resuelve a Dm en 1 sin borrar M3. Los silencios de 2/4/6 permanecen libres de arpegios. Asus4 de 8 pivota internamente a Am y después a F; HN sigue descansando. |
| 9–20 Decisión | **Una línea de HN a6, 9–12 completo −12; HN descansa 13–16; V1 PERF+CL confirman 17–20.** | OB a2+VC Long responden 13–16; CL responde M2 en 17–20 sin clímax prematuro. | VA Long marca 6/8 con notas largas agrupadas; no ostinato permanente. | V2 Long; HN solo fondo cuando no llama y siempre ≤74. | VC+CB Long + BSN Long; CB/BSN cubren el bajo cuando VC responde. | p→mp; **HN 50–62 (D3–D4); V1/CL 65–76**. Long/fingered, ataques suaves. | Aire real en 10/14/18; el handoff tras 12 no se computa como respiración. HN reposa 13–16. C7–F en 16–17 y 19–20; la segunda llegada lleva F en melodía. No se finge un solista de trompa. |
| 21–36 A dorio | **V1 PERF dirige toda 21–36**, sin cortes de cuerda en 24/28/32. | **OB/CL solo responden en los límites**, no comparten una dirección continua ni doblan literalmente a V1. | VA Spiccato en 6/8 y las **48 notas ya escritas** de arpegio GTR 21–28. HARP Normale opcional 29–36; si se omite, VA mantiene el motor. | V2 Long y HN a6 Long discreto ≤74. | VC+CB Long + BSN Long siempre bajo GTR. | mp→mf en 36; V1 62–81, VA 48–69; **GTR 55–67 (G3–G4)** en 21–28. Spiccato/Long; GTR uniforme, sin trémolo ni ligados. | GTR sale tras 28; HARP entra como opción en 29. Las marcas de 24/28/32 con duración cero son handoffs/articulaciones; el aire real pertenece a las respuestas de OB/CL. A7 de 36 cae engañosamente a Bb de 37. |
| 37–52 Desarrollo contrapuntístico | Rotación única: **VA 37–40 a altura base; VC 41–44 −12; CL 45–48 −12; HN 49–52 −12.** | M2 queda fragmentado dentro de esa rotación; BSN/OB solo añaden voces interiores previstas, sin copias agudas. Máximo tres voces principales. | Las entradas imitativas son el movimiento; V2 Long añade una figura sencilla solo si queda un plano libre. | V1 AT Long CS y V2 Long, retirados por turnos; HN Long de fondo solo cuando no dirige. | CB+BSN Long; VC no duplica bajo en 41–44. Pedales y fundamentales con espacio abierto. | mp→mf; **VA 63–74; VC 53–67 (F3–G4); CL 53–74; HN 57–67**. Long/Long CS; ninguna transposición parcial. | Aire real en 39/43/47. En 47, tras −12, la célula es exactamente **D4–A4–G4** y conserva el silencio final. D7–Gm en 48–49; HN −12 termina en A3 de 52. |
| 53–68 Reconstrucción | **53–56 V1: M3; 57–60 OB/CL: M1; 61–64 V1 PERF única dirección de M2; 65–68 V1/maderas: M1.** | HN entra como fondo 57–60, **no dobla M2 en 61–64** y realiza **M2 65–68 completo −12**. Solo M1+M2 se superponen en 65–68. | VA Spiccato; V2 Long se abre en octava desde 57. SYN 53–60 duplica pulso; 61–64 abre filtro y sale. | V2 Long, CL/BSN Long. Ninguna etapa introduce material nuevo. | VC+CB Long + BSN; **VC solo bajo en 65–68**, sin doblaje agudo. TRB/TBA fuera hasta 69. | mp 53 → f 68; V1 67–74 / OB-CL 67–79 / V1 72–83 / V1 69–79 por etapas; **HN 57–69 (A3–A4) en 65–68; F#4 = 66 final**. | En 62 G7 es color de IV; F–B realiza 7→3. En 63 **F5 (1)+E5 (0,5)** antes de G5. HN termina 68 en F#4, 13.ª anticipatoria; **V1/maderas rearticulan/sostienen F# al entrar 69**, sin añadirla a HN ni cruzar la barra en M2. SYN sale tras 64. |
| 69–82 Clímax global | **69–76 V1 PERF reexpone; E6 de 76 solo V1/FL. V1 PERF mantiene M1 aumentado completo +12 en 77–82; FL a2 solo se asigna a 77–79 y 81–82, con 80 completo en reposo y V1 cubriendo ese compás**, con D6 estructural en 82. | OB no recibe E6: se retira o responde una octava abajo. **HN realiza M2 77–82 completo −12; TPT tiene reducción independiente ≤81**, con D5 final. | V2+VA Spiccato 69–76 y Marcato Attack 77–82; actividad dirigida a una única llegada. | CL/BSN Long, V2 Long cuando no esté en corto. TRB/TBA Long 69–76 y Tenuto 77–80. | VC+CB Long + BSN; TRB/TBA refuerzan desde 69. Fundamentales/quintas graves y amplitud ≥42 semitones en 82. | f 69–80 → ff 81–82; **V1 66–88 en 69–76; V1/FL 81–88 en 77–82; HN 55–74; TPT 67–76**. HN/TRB Cuivre solo 81–82. | M1 queda por encima de M2 sin faders. HN/TPT conservan los silencios reales de 78/80. **El reposo completo de FL en 80 es `breath`/asignación real; V1 no se interrumpe y no cambia ninguna altura base ni la llegada.** No se añade una respiración genérica en 81. TIMP 69/77, roll 80–81 y golpe 82; CYM swell+golpe 81–82. TPT sale tras 82; HN descansa 83–84 como **exit de sección**, no breath interno. |
| 83–90 Liberación | CL a2 Long lleva M3 mayor 83–86; OB a2 lo continúa 87–90. | V1 AT Long CS responde con la cabeza de M1; HN vuelve suavemente desde 85. | VA Long; HARP Normale opcional solo 83–86, sin glissando. | V2 Long, HN Long desde 85; cuerdas agudas se retiran por pasos. | VC+CB Long + BSN Long; nunca desaparece el bajo orquestal. | mf 83 → p 90; registro 55–76. Long CS/Long; sin Cuivre ni nuevos ataques de TPT. | TPT/TIMP/CYM salen en 83 con cola natural; TRB/TBA salen en 85. A7 de 86 llega a D en 87. **A7 de 90 resuelve a D5 en V 1; D major queda completo en V 2** y G realiza 7–6 a F# al final de 90. |

## V. Un cielo para volver — 80 compases

| Cc. / sección | Dirección | Respuesta / contramelodía | Movimiento | Fondo | Bajo | Dinámica, registro y técnica | Entradas, salidas y continuidad |
|---|---|---|---|---|---|---|---|
| 1–8 Introducción | **FL SOLO 1–6** retoma M1 con F# temprano; D5 de 1 se completa como D major en 2. | **FL ya ha presentado M2 en 5; HN entra con su propia respuesta en 7–8**, completo −12. | VA Long con movimiento interior; HARP Normale opcional en dos ataques si aporta definición. | V2+VA Long, CL/BSN Long; sin TPT/TRB/TBA/TIMP. | VC+CB Long; D5 se abre a D major sin bajo sintético. | p→mp; **FL 66–83; HN 55–64 (G3–E4)**. TP/Long, vibrato poco en FL. | FL tiene aire real al final de 4/6/8; HN entra tarde y termina en A3. No cambian notas, transposiciones ni la asignación FL/HN. A7 de 8 resuelve a D de 9 con V1 y las mismas cuerdas/bajo, sin fanfarria. |
| 9–24 A, regreso | **V1 PERF dirige todos los huecos:** 9–10 base; 11–12 completo −12; 13–16 base; 17–19 base; **20 completo −12**; 21–24 base. | HN a6: **9–10 −12; reposo 11–12; 13–14 base; reposo 15–20; 21–22 base; 23–24 −12.** FL/OB/CL solo respuestas separadas. | VA Long/Spiccato ligero por unidades; V2 Long mantiene el tejido. | V2 Long y CL/BSN Long; V1 AT no dobla a V1 PERF. | VC+CB Long + BSN Long. | mp→mf; V1 67–76 / 62–76 / 67–79 / 69–78 / 66–74 / 67–78 por bloques; **HN 57–64 / 67–74 / 67–74 / 57–66** en sus entradas. | HN tiene reposo real 11–12 y 15–20; V1 lo cubre sin pausas inventadas. Los marcadores cero de 12/16/20/24 son articulación/handoff. 22 Em7/G, 23 D/A, 24 A7; la semicadencia queda abierta y TPT/percusión reposan. |
| 25–40 B lírico | CL a2 25–28, OB a2 29–32, VA Long 33–36 y CL/OB 37–40 rotan M3 en tercera mayor. | FL a2 y V1 PERF recogen **respuestas M1**, sin convertir V1 en dirección continua de 33–40. M2 permanece ausente. | HARP Normale 25–32; si se omite, V1 AT Pizzicato solo 25–32. V2 Long toma el movimiento interior 33–40. | V2 Long; HN reposa 25–36 y entra como fondo en 37. | VC+CB Long + BSN Long; bajo presente en todos los cambios de dirección. | mp; **dirección 55–79**, fondo 48–67. Long/Pizzicato opcional; CEL solo notas aisladas en 25/28. | Aire real en 26/31/34/38. En **34 C5 dura una negra y pasa directamente a E5 en el pulso 3**, sin B4; en 38 C5→B4 sí es 4–3 sobre G. 37 Emadd9/D; D7–G en 28–29/31–32. |
| 41–48 Retransición | V1 PERF/maderas conservan M1 en la octava escrita; HN a6 realiza M2 en **toda la entrada −12**. | FL/OB/CL responden con Long/Staccato; M3 queda solo como nota interior resuelta. | V2+VA Spiccato; se añade una familia o registro cada dos compases. | CL/BSN Long; V2 Long cuando no ejecuta el motor. | **VC/CB solo bajo, sin doblar M2**; BSN Long sobre A. | mp→f; **V1/maderas 69–78; HN 57–69**. Long/Spiccato; TIMP entra 45. | HN reposa 41–42/45 y respira en 46; M2 entra en 43. V1/maderas dejan espacio en 43/45. TIMP roll y CYM soft swell 47–48 terminan en 49; el pedal A no se interrumpe. |
| 49–64 A″, cielo compartido | V1 PERF dirige 49–56 en octava base y 57–64 con FL. **D6 de 63–64 solo V1/FL**; TPT nunca copia esa altura. | HN solo **51–52 completo −24; 55–56 completo −12; 59–60 completo −12**. TPT escribe reducciones propias, no la línea V1. | V2+VA Spiccato 49–56; Marcato Attack selectivo 57–64 sin duplicar todas las líneas. | CL/BSN Long; HN Long solo en sus tres enunciados. | VC+CB Long + BSN; TRB/TBA Long 49–64; TPT a2 Long con reducción independiente. | f 49–60 → ff contenido 61–64; V1 67–88 / 67–86; **HN 50–64 / 57–67 / 57–67; TPT 66–78 / 66–76**, con **D5 en TPT 63–64**. Sin Cuivre. | HN reposa 49–50/53–54/57–58/61–64. V1 respira al final de 56 y durante el inicio de 61. **TPT 49–56: A4 de 52 `beat 0` y G4 de 54 `beat 0` se sustituyen por silencios de 1 qn = 0,60 s cada uno; se conservan el resto de onsets y el reposo final de 56. TPT 57–64: A4 de 60 `beat 0` se sustituye por 1 qn de silencio y 61 completo por 4 qn de silencio; TPT vuelve en 62 y sostiene D5 en 63–64.** Son `breaths` reales, no articulaciones cero. A4→G4 dentro de 54 es transformación de la reexposición respecto de 14. TIMP 49/57/61 y roll 62–63; CYM solo golpe 49. PAC 63–64. |
| 65–72 Coda íntima | **GTR L 65–68 es melodía únicamente, sin arpegio**; CL a2+V1 PERF asumen 69–72. | CL responde a GTR; OB a2 responde a V1 en 69–72. | VA Long CS mantiene movimiento interior; no se añaden HARP, CEL ni Pizzicato como arpegio sustituto. | V2+VA Long CS durante toda la coda; reducción real desde 65. | VC+CB Long + BSN Long durante toda la intervención de GTR. | p→mp; **GTR 57–67 (A3–G4); V1 62–79**. Long CS/Long; sin vibrato automático. | En 68, **B3 (0,5)→A3 (0,5)** en el pulso 4 y «4 y»; A3=57 es el objetivo. La orquesta conserva D–C# en 68 y C#–D en 69. C natural de 70 baja a B en 71; SYN ausente. |
| 73–80 Coda final | **V1 PERF conserva toda la melodía; FL/OB tocan 73–75, reposan 76 completo y se reanudan en 77–78/80**, concluyendo en D5; no hay cadencias encadenadas: 75 es llegada interna y 80 el cierre. | **HN a6 responde 79–80 completo −12 y termina en D4**; CL/BSN sostienen interiores. TPT solo reducción. | V2+VA Long/Marcato Attack ligero 73–76; todo pasa a Long 77–80. | V2 Long, CL/BSN Long, HN Long 79–80; retirada interior sin borrar V1 en 79. | VC+CB Long; TRB/TBA Long 73–78/80; D fundamental en 80. | mf 73–78 → p interior 79 → mf 80; **V1/maderas 69–83; HN 57–66; TPT 67–78**, con D5 final en V1/maderas/TPT y D4 en HN. Sin Cuivre. | Los handoffs cero de 76/78 no son aire. **El reposo de FL/OB en 76 es real y no corta V1 ni la llegada interna. En TPT, B4 de 76 `beat 0` se sustituye por silencio de 1 qn = 0,60 s; se conservan D5–F♯5–B4 posteriores, el reposo completo de 79 y D5 de 80.** V1/maderas siguen en 79 y HN entra 79−12; TPT vuelve solo en 80. TIMP hit 73/80 a mf; GTR/SYN/HARP/CEL fuera; sin fade ni cadencias tras 80. |

---

# 7. Plan cerrado de apoyo y color

## 7.1. Ample Guitar L

| Movimiento | Compases | Función y realización ya escrita en `02` |
|---|---:|---|
| I | 25–28 | Respuesta y **32 notas de arpegio**, p–mp; VC/CB y V2/VA sostienen bajo y armonía. |
| II | 41–48 | **64 notas de arpegio** y respuesta melódica en 45–46; ataque natural, sin acordes de bloque ni duplicación del bajo. |
| III | 9–12 | M1 diatónico en F como recuerdo, pp–p; OB/V1 responden y las cuerdas nunca se retiran. Sin arpegio. |
| IV | 21–28 | **48 notas de arpegio** uniforme en 6/8; retirada exacta antes del desarrollo. |
| V | 65–68 | Última respuesta pp–p, **melodía sin arpegio**; CL/V1 continúan en 69–72. |

**B11 resuelto:** `02-melodias.json` ya contiene **144 notas de arpegio** —32+64+48—, cada una con onset, duración, cuerda, traste, posición, dedo izquierdo, dedo derecho y resonancia. Los onsets son sucesivos; solo hay solapes resonantes entre cuerdas compatibles. El apoyo evita duplicar VC/CB/BSN y en II 45–46 deja libre la cuerda de la melodía. No hace falta diseñar ni añadir otro arpegio.

- Plugin: `VST3:Ample Guitar L (Ample Sound)`; `Sustain` = MIDI 24 solo al inicio o si cambiara la técnica. La primera entrada real es I 25: existe margen vacío suficiente y ninguna nota se coloca en el tiempo cero.
- `String Force` 2–3 ticks antes de cada nota: MIDI 31–36 = cuerdas 6ª→1ª; **canal MIDI = `string−1`**. La parte de `02` ya contiene mástil y digitación; en acordes, separar las notas al menos 8 ticks para asociar cada selección de cuerda.
- `S-Auto Mod Tog = 0`, `Auto Legato = 0`, `Cycle Plus Tog = 1`, `Play Mode = Instrument` (0). No heredar el estado fresco con Auto Mod activo.
- **Arpegios I/IV:** `M-Start Time = 0,4` (20 ms), `M-Release Time = 0,02` (aproximadamente 230 ms), notas 25 ms antes. **II:** `M-Start Time = 0` y `M-Release Time = 0` (50 ms), notas 45 ms antes. **III/V no usan configuración de arpegio:** línea natural con `M-Start Time = 0`, `M-Release Time = 0` y notas 45 ms antes, salvo ajuste auditivo posterior.
- Velocity orientativa: pp 26, p 38, mp 46, mf 54–62. Mantener la escritura ordinaria por debajo del salto de capa 64–72; no superar 70 porque ninguna aparición exige f/ff.
- CC1 = 0 salvo vibrato dibujado en una nota melódica larga expresamente indicada. No CC1 global sobre arpegios. Sin armónicos, trémolo, hammer/pull, slides, rasgueado ni golpes en este álbum.

## 7.2. Sintetizador único: ReaSynth

Se elige **`ReaSynth`**, ya soportado y con comportamiento medido en el perfil, en lugar de añadir otro sintetizador. No se usa ningún preset por nombre ni se presupone mapa CC de SSO.

| Movimiento | Compases | Gestor sonoro y límite |
|---|---:|---|
| I | 33–36 | Entra **sobre G en 33 como anticipación tímbrica; E major se revela en 34**. Resonancia aguda, sin pulso ni graves. |
| II | 1–8 y 57–64 | Pulso filtrado medio/agudo y secuencia subordinada al ostinato; fuera en 65–68 y en todo el clímax. |
| III | 37–44 y 49–52 | Espectro medio inestable bajo las cuerdas; después filtro que se cierra hasta dejar el pedal orquestal. |
| IV | 53–64 | Secuencia de pulso 53–60 y apertura audible de filtro 61–64; fuera antes de 65. |
| V | Nunca | La resolución es acústico-orquestal. |

- No bajo de seno, subgrave, pad grave, melodía principal ni sustitución de voces orquestales.
- Velocity y automatización del filtro se fijan tras identificar y probar los parámetros reales; no se asigna CC1/CC11/CC21 por analogía con SSO.
- Si `Pulse Width ≠ 0,5`, insertar `JS: Filters/dc_remove` después de ReaSynth por el DC offset documentado.
- Cada entrada y salida tiene una función sintáctica; no hay riser de ruido continuo.

## 7.3. Arpa, celeste, timbales y platillo

- **HARP disponible, uso opcional por economía:** I 29–36; IV 29–36 y 83–86; V 1–8 solo dos ataques si son necesarios y V 25–32. No suena en V 65–68. Si se omite, el movimiento pasa a VA/V1 Pizzicato donde las tablas lo indican; no se prolonga GTR para sustituirla.
- **CEL disponible, uso opcional:** únicamente notas aisladas en V 25/28; puede omitirse sin sustituirla. No suena en V 65–68, nunca dobla un ff ni se usa como brillo permanente.
- **Afinación de TIMP, alturas de concierto:** I–III, dos tambores Re/La; IV, Re/La hasta 36 y Re/La/Sol desde 53, con tiempo de cambio en 37–52; V, La preparado para 41–48 y Re/La/Sol disponibles desde 49, preparados durante 25–40. Nunca más de cuatro tambores.
- **Mapa de TIMP pendiente:** la zona de hits observada es aproximadamente MIDI 47–75 y se observó salida una octava por debajo, pero la correspondencia tecla→altura no está completamente verificada. No escribir alturas definitivas ni transponer automáticamente hasta probarla.
- **CYM:** IV 81–82 y V 47–49; nada más. Es la única percusión adicional a TIMP y responde a una instrucción expresa de la dirección. No se añaden caja, gran cassa, sub boom ni percusión de trailer.

---

# 8. Lista final de hosts, patches y evidencia

**Disponibilidad actual:** la integración ha comprobado mediante `list_patches` que existen los estados guardados de **todos los hosts SSO previstos**, incluidos Flutes, Oboes, Clarinets, Bassoons, Trumpets, Tenor Trombones, Tuba, Harp y Celeste. Esto confirma que el patch guardado está disponible para cargar; **no afirma que su contenido interno, keyswitches, latencias o respuesta CC hayan vuelto a medirse hoy**. Esos datos siguen apoyándose en la documentación y lecturas previas, sin una nueva medición implícita.

| Orden | Pista host | Patch/FX exacto | Disponibilidad y evidencia | Uso |
|---:|---|---|---|---|
| 1 | FL SOLO TP | `SSO - Flute Solo - Total Performance` | **Disponible (`list_patches`)**; sin nueva medición interna | Líneas expuestas de I y V; sin keyswitches. |
| 2 | FL a2 AT | `SSO - Flutes a2 - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Respuestas y tutti. |
| 3 | OB a2 AT | `SSO - Oboes a2 - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Respuestas, recuerdo y dirección rotativa. |
| 4 | CL a2 AT | `SSO - Clarinets a2 - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Respuestas y líneas líricas/graves. |
| 5 | BSN a2 AT | `SSO - Bassoons a2 - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Bajo de madera y respuestas. |
| 6 | HN a6 AT | `SSO - Horns a6 - All techniques` | **Disponible (`list_patches`)**; sin nueva medición interna | Dirección, fondo y continuidad de metal. |
| 7 | TPT a2 AT | `SSO - Trumpets a2 - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Solo ventanas reservadas. |
| 8 | TRB a2 AT | `SSO - Tenor Trombones a2 - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Llegadas y clímaxes. |
| 9 | TBA AT | `SSO - Tuba Solo - All techniques` | **Disponible (`list_patches`)**; articulaciones leídas previamente, sin nueva medición interna | Bajo estructural en llegadas. |
| 10 | TIMP | `SSO - Timpani` | **Disponible (`list_patches`)**; sin nueva medición interna | Hits, rolls y swells documentados. |
| 11 | CYM 1 | `Symphony Series - Cymbal 1` | **Capturado y soportado/medido previamente** | Solo IV 81–82 y V 47–49. No es SSO. |
| 12 | HARP N | `SSO - Harp - Normale` | **Disponible (`list_patches`)**; rango leído previamente, sin nueva medición interna | Color opcional; Normale solamente. |
| 13 | CEL | `SSO - Celeste` | **Disponible (`list_patches`)**; rango leído previamente, sin nueva medición interna | Color opcional, p–mf. |
| 14 | V1 PERF | `SSO - Violins 1 - Performance` | **Disponible (`list_patches`)**; sin nueva medición interna | Melodía monofónica con legato por solape. |
| 15 | V1 AT | `SSO - Violins 1 - All techniques` | **Disponible (`list_patches`)**; sin nueva medición interna | Divisi, fondo y técnicas no Performance. |
| 16 | V2 AT | `SSO - Violins 2 - All techniques` | **Disponible (`list_patches`)**; sin nueva medición interna | Segunda voz, fondo y movimiento. |
| 17 | VA AT | `SSO - Violas - All techniques` | **Disponible (`list_patches`)**; sin nueva medición interna | Dirección interior, fondo y motor. |
| 18 | VC AT | `SSO - Celli - All techniques` | **Disponible (`list_patches`)**; sin nueva medición interna | Cantabile, bajo y motor. |
| 19 | CB AT | `SSO - Basses - All techniques` | **Disponible (`list_patches`)**; sin nueva medición interna | Bajo orquestal; sin capa sub. |
| 20 | GTR L | `VST3:Ample Guitar L (Ample Sound)` | **Plugin soportado y medido previamente**; no se presupone captura de preset | Solo I 25–28, II 41–48, III 9–12, IV 21–28, V 65–68. |
| 21 | SYN | `ReaSynth` | **Plugin soportado y medido previamente**; sin preset por nombre | Solo las ventanas de I–IV; `JS: Filters/dc_remove` condicional. |

**Patches deliberadamente no incluidos:** Celli Performance, Horns a2 Performance, Solo Cello Performance, Horns a2/Solo Horn para suplir solistas, Bass Clarinet, Harp Glissandi/Flageolet, cualquier patch SSO de platillo no leído, Mini V3 y una segunda instancia de cada sección. Si una revisión los hace imprescindibles, primero se actualiza este plan y se confirma su disponibilidad.

---

# 9. Riesgos y controles

| Riesgo | Señal | Corrección obligatoria |
|---|---|---|
| Disponibilidad confundida con calibración | `list_patches` muestra el estado guardado, pero el contenido interno no se ha vuelto a medir hoy | Cargar el patch disponible y conservar la evidencia documental previa; medir ataque, CC y comportamiento cuando se programe, sin afirmar que la existencia ya los valida. |
| Cambio simultáneo de articulación en un host | Un acorde Long convive con Spiccato/Pizz/Tremolo en la misma sección | Reasignar una función a otra sección o separar instancias como excepción revisada. Nunca enviar keyswitches contradictorios. I 45–48 usa VA Spiccato+VC Long CS; II 89–96 mantiene VC siempre Long CS. |
| Transposición parcial de una figura | Una nota aguda se baja sola y rompe el contorno o la cadencia | Aplicar `transposition` al bloque completo indicado en `02`; las reducciones TPT usan sus propias notas, nunca una copia plegada de V1. |
| Respiración ficticia | Un marcador de duración cero se cuenta como aire o una frase terminada recibe breath en el compás siguiente | Usar `articulation`/`handoff`/`exit`; III 48 e IV 83 son metadatos de sección. E5 de I 12 no se acorta. |
| a2/a6 confundido con solista | III/IV pierden intimidad aunque CC1 sea bajo | Reconocer la limitación; revisar escucha. No afirmar que HN a6 o VC de sección son solos. Un patch solista exigiría decisión y captura adicionales. |
| Latencia A tratada como medida | Ataques o ligados llegan antes/después al cambiar de patch | Medir por sección y articulación; corregir una sola compensación y registrar el resultado. |
| Performance genera portamento | Un ligado humanizado cae por debajo de velocity 20 | Mantener fingered 20–84; portamento solo si se escribe expresamente. Confirmar las zonas de la versión instalada. |
| Flutter accidental en FL SOLO | CC21 queda en 0–9 | Mantener CC21 ≥10; comenzar rampas en 12 y revisar cada pasaje. |
| Timbales a altura incorrecta | La nota escrita no coincide con el centro tonal | Probar tecla→altura antes de producir; no aplicar +12 por analogía con otra librería. |
| Tutti permanente o clímax plano | Todas las familias suenan en todos los compases o IV no supera lo anterior | Restaurar reposos y entradas por etapas; reservar TPT/Cuivre/CYM y el máximo span para los puntos indicados. |
| IV eclipsa formalmente al V | V parece una coda sin llegada propia | Mantener V 49–64 amplio y cadencia completa; no añadir agresividad, sino claridad temática, registro y conducción a Re. |
| Guitarra/síntesis desplazan a la orquesta | El bajo o fondo desaparece durante GTR, o SYN contiene graves/melodía | Restituir VC/CB + fondo orquestal; retirar SYN y limitar GTR a los compases cerrados. |
| Barro grave | Intervalos cerrados bajo 45 o demasiadas clases de altura | Revocear con fundamentales/quintas/octavas; quitar doblajes graves antes de subir la melodía. |
| Color opcional convertido en obligación | HARP/CEL bloquean la plantilla | Omitir CEL; aplicar los repartos Pizzicato previstos para HARP sin alterar compases ni ampliar GTR. |
| ReaSynth introduce DC o protagonismo | Pulse Width distinto de 0,5 o graves/pulso cubren cuerdas | Insertar el filtro DC documentado y reescribir/filtrar la capa; no subir la orquesta para compensar. |

---

# 10. Comprobaciones antes de MIDI y después del mockup

## A. Documental y de patches

- [x] Los 21 hosts tienen exactamente el patch indicado y **los 18 hosts SSO están disponibles por `list_patches`**; esta comprobación no equivale a una nueva medición interna.
- [ ] Al cargar, descartar un estado Kontakt vacío y confirmar la articulación iluminada con prueba posterior; la disponibilidad del nombre no prueba por sí sola su contenido.
- [x] `02` ya contiene **144 notas de arpegio con mástil y digitación**: 32 en I, 64 en II y 48 en IV; III/V no llevan arpegio.
- [ ] Solo se usan los keyswitches de la tabla; no hay CC32/UACC accidental, rips, falls, trinos, glissandi, armónicos ni efectos no escritos.
- [ ] V1 PERF y FL SOLO TP no reciben keyswitches ni acordes; sus solapes y velocidades pertenecen a las zonas documentadas.
- [ ] El mapa tecla→altura de TIMP está comprobado y la afinación/cambio de tambores es viable.

## B. Forma, funciones y continuidad

- [ ] Las **36 secciones** conservan los límites de `00-direccion.md` y los 386 compases totales.
- [ ] Cada sección tiene dirección, respuesta/contramelodía definida o ausencia justificada, movimiento, fondo, bajo y transición; ninguna desaparición es accidental.
- [ ] I 48, II 72 y III 48 contienen exactamente los silencios previstos; no se añaden pausas entre movimientos.
- [ ] Los cuatro enlaces entre movimientos resuelven en el primer compás siguiente; V 80 es auténtica perfecta en Re y decae naturalmente.
- [ ] Toda repetición cambia al menos registro, armonía, textura, instrumentación o cadencia; no hay un tercer enunciado con idéntico color por defecto.

## C. Idiomática horizontal y vertical

- [ ] Todas las notas y doblajes están dentro del rango práctico o tienen excepción documentada; no se pliegan octavas a mitad de frase.
- [ ] Ningún viento/metal supera el límite de aire; HN/TPT descansan tras registros altos y las respiraciones no truncan finales estructurales.
- [ ] CB no ejecuta figuras rápidas graves; TBA no tiene cortas bajo MIDI 38; no hay close position fangosa bajo MIDI 45.
- [ ] Las contramelodías difieren de la dirección en al menos uno —preferiblemente dos— de ritmo, registro y timbre.
- [ ] Cada crescendo añade instrumentos/octavas y cada liberación retira capas de forma audible.

## D. Reserva, apoyo y balance

- [ ] TPT suena solo en II 81–88, IV 77–82, V 49–64 y V 73–78/80; III no contiene trompetas.
- [ ] IV 81–82 es el máximo global; V 61–64 conserva amplitud sin Cuivre ni igual agresividad.
- [ ] GTR y SYN aparecen exclusivamente en sus compases asignados; SYN nunca participa en V ni en los clímaxes.
- [ ] La orquesta mantiene armonía y bajo bajo toda aparición de GTR; no existe bajo de seno/subgrave electrónico.
- [ ] Cuerdas y maderas siguen siendo audibles en los tutti; primero se reduce metal/percusión/fondo, no se suben faders de la melodía.
- [ ] CEL no aparece en ff; HARP no usa pedales, glissandi o armónicos no verificados.

## E. Programación y validación audible

- [ ] Un host All techniques nunca recibe dos articulaciones simultáneas; cada item tiene una sola técnica y su keyswitch llega antes del note-on.
- [ ] CC1 y velocity tienen forma dentro de figura, frase y sección; no hay carriles planos ni curvas idénticas copiadas a todos los instrumentos.
- [ ] CC11 se limita a trim/respiraciones; CC21 respeta las zonas de cada patch y nunca deja flutter accidental en FL SOLO.
- [ ] Latencias A se calibran antes de fijar el mockup; no se duplican anticipación de nota y track delay.
- [ ] Ample lleva String Force por nota, canal/cuerda coherente, Auto Mod y Auto Legato desactivados; ReaSynth recibe filtro DC cuando corresponde.
- [ ] Se revisan por secciones stems de cuerdas, maderas, metal, percusión y apoyos, además del master, para detectar huecos, saltos y enmascaramientos.
- [ ] La revisión final incluye **escucha humana**. Renderizar o medir niveles no demuestra por sí solo calidad emocional, naturalidad idiomática ni inteligibilidad temática; este documento no afirma haber escuchado el álbum.

---

# 11. Trazabilidad de la revisión incorporada

Esta tabla fija la realización única y evita reintroducir variantes descartadas. Las alturas citadas son sonantes y las transposiciones afectan al bloque completo.

| Hallazgo | Corrección incorporada en este documento |
|---|---|
| **B11** | §7.1: 144 notas de arpegio ya escritas —I 32, II 64, IV 48— con mástil, digitación y resonancia; V 65–68 no tiene arpegio ni configuración de arpegio. |
| **B12** | II: HN 5–8 −12; HN conserva 17–18 y V1 toma 19–20; VC 47–48 −12; HN 53–56 −12; V1 dirige 81–88 y TPT usa reducción 67–79 sin D6/E6. |
| **B13** | III 45–47: HN toca M2 completo −12, registro 57–69; V1 conserva M3 sin transposición en 73–76 y ambos planos quedan separados. |
| **B14** | IV: VC 41–44 −12, CL 45–48 −12, HN 49–52 −12; V1 solo en 61–64; HN 65–68 −12 y VC solo bajo; en 77–82 M1 +12, M2 HN −12 y TPT reducción ≤81. |
| **B15** | V: HN 7–10 −12, reposo 11–12/15–20, 21–22 base, 23–24 −12; 41–48 −12; 51–52 −24, 55–56/59–60 −12; D6 de 63–64 solo V1/FL; HN 79–80 −12 y D4 final. |
| **B16** | I 45–48: solo VA Spiccato; VC Long CS con CB Long, sin Spiccato simultáneo ni segunda instancia. |
| **B17** | II 89–96: VC Long CS también en bajo/divisi; CB/BSN Long. VA toma el fragmento agudo de 89 y BSN/HN realizan 95–96. |
| **I01** | I 18: D5 (1)→C5 (1) en pulsos 3/4 antes de B4 de 19; no se cambia C major. |
| **I02** | I 21: Emadd9/D con D en el bajo y conducción C#–D/G–F#; F#→G en 22. |
| **I03** | I 37–42: C/D–G/D–C/D–G/D–C/D–G/D sobre D inmóvil, sin símbolos genéricos. |
| **I04** | Símbolos de realización: II 76 A7; III 9 F6; III 41 Ebmaj7add9; V 22 Em7/G; V 23 D/A; V 37 Emadd9/D; V 52 A7. No se transportan abreviaturas al acompañamiento. |
| **I05** | III 49–52: VC/CB solo D/A; F4 es exclusivamente melódica, F–A de 50 es color y F4→E4 de 52–53 alimenta Dmadd9. |
| **I06** | III 26 Ebmaj7 y 34/42 Bbmaj7/D; D4→C4 en 26–27 y A4→G4 al entrar Gm9 de 43, sin generalizar maj7 a otros Bb. |
| **I07** | IV 62 G7 es color de IV; F–B realiza 7→3. En 63 F5 (1)+E5 (0,5) antes de G5; E5–A5 de 64 recupera la cuarta justa. |
| **I08** | IV 68: HN termina en F#4 como 13.ª anticipatoria; V1/maderas rearticulan/sostienen F# al entrar 69 sin añadirla a HN ni cruzar la barra en M2. |
| **I09** | V 68: B3 (0,5)→A3 (0,5), objetivo A3=57; la orquesta conserva D–C# en 68 y C#–D en 69. |
| **I10** | II 1–4 sin HN; HN entra 5–8 completo −12, registro 50–64, y respira al final de 7. |
| **I11** | II 69–72: V1 PERF realiza toda la línea y el tresillo, rango 67–85; HN solo notas interiores de A7 entre 53–72. |
| **I12** | II 89 agudo a VA; III 61–64 queda en OB 62–79 y VC solo bajo; IV 9–12 HN −12 (50–62); E6 de IV 76 solo V1/FL, sin E6 en OB. |
| **I13** | Terminología base: «una línea de VC Long CS» en III 1–8 y «una línea de HN a6» en II 95–96/IV 9–12; ninguno se presenta como solista. |
| **I14** | III 33–36 = CL a2, zona 50–70, sin identidad Bass Clarinet. |
| **I15** | III 23 M1 invertido = V1; M3 = VA/OB. IV 17–20 = V1+CL con HN ≤74; IV 21–36 = V1 director continuo y OB/CL solo respuestas. |
| **I16** | Reserva V1: II 25–28 y 73–76 −12; V 11–12 y 20 −12. Los bloques posteriores recuperan registro antes de los clímaxes. |
| **I17** | IV 77–82: V1/FL realizan M1 aumentado +12, A5–E6 y D6 en 82; **FL reposa 80 y V1 lo cubre**; HN queda bajo M1 y TPT nunca recibe C#6/D6. |
| **I18** | III 9–16 = M1 diatónico en F como recuerdo, en GTR y después OB/V1; no se etiqueta como M3. |
| **M01** | §3.2 y tablas: duración >0 = aire; duración 0 = articulación/handoff/exit. E5 de I 12 no se acorta; III 48 e IV 83 son metadatos de sección, no respiraciones internas. |
| **M02** | V 14→54 se describe como transformación de reexposición, no resolución retardada. V 34 contiene C5→E5 sin B4; C5→B4 de 38 es la auténtica 4–3 sobre G. |
| **M03** | I 33 SYN sobre G y E major en 34; IV 90 A7→D5 en V 1, con D major completo en V 2. |
| **M04** | Zonas corregidas: I 25–36 V1 62–80; III 17–24 VA 50–69; **V 1–8 FL 66–83 según R04**; V 25–40 dirección 55–79; V 65–72 V1 62–79. |
| **R01** | II 45–46: GTR conserva melodía y arpegio, sin layer melódica de VC; **VC Long solo 47–48 −12**, mientras V2/VA y CB/BSN mantienen armonía y bajo. |
| **R02** | Aire nuevo de realización: II TPT 85 `beats 0–2` = 2 qn de silencio; IV FL 80 completo en reposo; V TPT 52/54/60 `beat 0` = 1 qn cada uno y 61 = 4 qn; V TPT 76 `beat 0` = 1 qn. Detalle y conservación de llegadas en §3.2 y §6. |
| **R03** | I OB 18 `beat 3.5` = 0,5 qn de aire tras C5 0,5; III CL 34 `beat 2.5` = 0,5 qn tras F4 0,5; V FL/OB 76 completo en reposo, con V1 continuo y regreso de maderas en 77. |
| **R04** | Etiquetas sonantes: II V1 25–28 = 62–76; II V1 73–76 = 62–76 y 77–80 = 69–86; II GTR 45–46 = 55–67; IV GTR 21–28 = 55–67; IV VC 41–44 = 53–67; IV HN 65–68 = 57–69; V FL 1–6 = 66–83; V HN 59–60 = 57–67. La etiqueta VC 45–46 se elimina por R01. |
| **R05** | V 1–8: **M2 responde en 5 y vuelve fragmentado en 7–8**; FL ya lo ha presentado en 5 y HN entra con su propia respuesta en 7–8, sin cambiar notas, transposiciones ni asignación. |
