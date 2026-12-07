# Muestra de formato: SSO Solo Violin (Performance legato)

Borrador para juzgar el formato. Reescribe la nota «receta validada del violín solo» sin cambiar
su contenido, separando lo que es medida de lo que es juicio de oído. No sustituye nada todavía.

Cómo leerlo:

- **Hechos**: qué hace el patch cuando se mueve algo. No dicen qué conviene.
- **Casos**: qué se probó en un pasaje, qué dijiste y por qué creo que pasó. Orientan, no obligan.
- **Punto de partida**: lo mejor encontrado hasta ahora, con lo que le falta.

Los motivos marcados como *hipótesis* son míos y no están comprobados.

---

## 1. Hechos medidos

Medidos en REAPER con micro-pruebas (25–27 nov 2026), patch 1.3.4.

**Controles**

| Control | CC | Comportamiento |
|---|---|---|
| Dynamics | 1 | Dos capas de muestras con un salto entre 84 y 86. Dentro de la capa suave es solo ganancia. La capa fuerte cambia de nivel según la nota (de −3,5 a +6 dB respecto a la suave). El patch suaviza el CC por dentro (≈0,13 s al bajar, ≈0,20 s al subir). |
| Expression | 11 | Ganancia pura, actúa en 2–3 ms. |
| Vibrato | 21 | Interruptor en 64/65, sin valores intermedios: 0–64 ≈ 3 cents, 65–127 ≈ 31 cents que bajan a 20. También elige el juego de transiciones de legato. |
| Bow Emph. | 17 | Interruptor entre 64 y 72, se lee en cada nota. Activado: el ligado de dedo une más lleno (−6,3 → −2,9 dB) y llega 75 ms más tarde; el cambio de arco llega 95 ms más tarde con un bulto de +3,5 dB en la nota anterior. |
| Mute | 16 | Sin medir. |

**Velocity (juego lento, que es el que usa todo lo que no baje de ~0,2 s entre notas)**

- 1–19 portamento, 20–84 ligado de dedo, 85–127 cambio de arco.
- Dentro de la zona de arco, todas las velocities dan la misma transición.

**Uniones entre notas**

- Solapes o huecos de menos de 55 ms suenan ligados. Un hueco de 60 ms o más da un ataque nuevo.
- El ligado depende de a qué muestras llega:

| Llegada | Tiempo hasta la nota | Hueco |
|---|---|---|
| Muestras sin vibrato, CC1 55–80 | 260–280 ms | −7 dB |
| Muestras con vibrato, CC1 55–80 | ~140 ms | — |
| Muestras con vibrato, CC1 100–120 | inmediato | −1 a −3 dB |

- Ataque tras hueco de 60 ms: habla en ~90 ms con golpe de arco, hueco de −7 dB. Con 100 ms el
  hueco se duplica. Por debajo de velocity ~70 el ataque vuelve a ser lento.
- Cruzar 84–86 de CC1 sobre una nota que suena reinicia la muestra y el vibrato desaparece ~0,8 s.
  Cruzarlo 0,15–0,30 s antes del inicio de una nota es limpio.
- El ligado de dedo habla ~35 ms más tarde que el de arco.
- Dos notas iguales solapadas: el final de la primera corta la segunda.

**Otros**

- Pitch bend: ±100 cents, lineal, por canal (en un ligado también dobla la cola de la nota
  anterior). Un vibrato escrito con pitch bend mide 0,74 veces lo escrito.
- Trino: notas iguales de ~70 ms separadas por 5 ms alternan limpias (16 de 16). Solapadas o
  desiguales se quedan pegadas en una altura.
- Micrófono: con Close el ligado llega en 110–125 ms (±5–15); con Tree, que es el que carga el
  patch, en 150–240 ms (±30–43).
- Nivel por nota: las muestras van por zonas de tono entero con hasta 8 dB de diferencia en Close.
- Primera pasada tras abrir el proyecto: los primeros 1–2 ligados llegan 26–220 ms tarde. Unas
  notas mudas de calentamiento antes de la música lo evitan.

---

## 2. Casos de oído

Todos sobre el Canon de Pachelbel, pista `SSO SVN`: línea cantabile, lenta en la primera mitad y
en corcheas después.

### Caso 1 — Ligado sobre muestras con vibrato y con las dos capas (toma P6)

- **Antes:** inicios de nota sobre muestras sin vibrato. Dijiste: «como una vocal que entra
  lentamente… parece un violinista que acaba de empezar».
- **Cambio:** vibrato del patch activado en cada inicio de nota ligada y capa fuerte en las
  frases más intensas.
- **Dijiste:** «has mejorado bastante. Pero bastante, bastante».
- **Motivo:** el hecho de la tabla de uniones. La transición solo encaja con las muestras con vibrato.
- **Qué no convence aún:** el vibrato queda en 20–24 cents y no se puede dosificar. En las tomas
  P1/P2, ese mismo vibrato siempre puesto en la mitad rápida te sonó «muy exagerado».
- **Ámbito:** líneas ligadas con este patch. No dice nada de notas separadas ni de pasajes donde
  se quiera un sonido sin vibrato, aunque el precio sea una entrada más lenta.

### Caso 2 — Vibrato hecho con pitch bend (toma P3)

- **Qué era:** muestras sin vibrato y vibrato continuo dibujado con pitch bend, siguiendo la dinámica.
- **Dijiste:** «No me gusta cómo queda el vibrato con el pitch bend».
- **Motivo (*hipótesis*):** la prueba mezcla dos cosas. Esa toma iba sobre muestras sin vibrato,
  que son justo las que dan la entrada lenta del caso 1. No se sabe cuánto del rechazo era el
  pitch bend y cuánto la entrada.
- **Abierto:** el pitch bend no se ha oído nunca sobre una línea que ya suene limpia. Es la única
  vía conocida para un vibrato gradual en este patch.
- **Ámbito:** este violín y esa forma concreta de dibujarlo.

### Caso 3 — Ataque real en cada cambio de arco (toma P5)

- **Qué era:** cada arco nuevo con hueco de 60 ms y ataque; las ligaduras, ligadas.
- **Dijiste:** «No, esto no funciona bien. Tiene que ser ligado. Los arcos tienen que respetarse.
  Ahora suena demasiado exagerado». Antes, con huecos de 80 ms: «le falta aire», «suena a bug».
- **Cambio que gustó:** marcar el arco con la zona de velocity (arco 86–124, dedo 40–82), sin huecos.
- **Motivo (*hipótesis*):** en una línea cantada, un golpe de arco en cada cambio rompe la frase.
- **Ámbito:** frase cantabile. En un pasaje marcado o détaché el ataque con hueco puede ser
  justo lo que se busca; no se ha probado.

### Caso 4 — A tempo (toma P7)

- **Antes:** tiempos copiados nota a nota del intérprete de referencia. Dijiste: «un poco descontrolado».
- **Cambio:** solo el pulso de negra de la referencia, suavizado; dentro del pulso, el ritmo de la partitura.
- **Dijiste:** «Vale, mucho mejor».
- **Motivo (*hipótesis*):** los microtiempos de otro violinista, pasados a un patch que responde
  distinto, dejan de sonar a intención y suenan a imprecisión.
- **Ámbito:** rubato copiado. No dice nada de un rubato decidido para la frase.

### Caso 5 — Un portamento que no pediste (toma P6)

- **Qué era:** un portamento que puse a propósito en un salto.
- **Dijiste:** «algún glissando que se te ha colado».
- **Motivo:** no lo esperabas en esa línea y yo no avisé.
- **Ámbito:** no significa que el portamento esté mal. Significa que, si lo pongo, lo digo.

### Caso 6 — Movimiento de la dinámica dentro de la nota (tomas v9, v12, P7, P8)

- **Qué era:** CC1 siguiendo la envolvente de cada nota de la referencia.
- **Dijiste:** «no es natural ni correcto» (v9); «el control de dinámica vibra y eso no es lógico» (v12).
- **Cambio que gustó:** una sola línea lenta por frase. Luego pediste relajarla «solo un poquito»
  porque sonaba con demasiada fuerza (P8).
- **Motivo (*hipótesis*):** el movimiento venía de copiar medidas, nota por nota, sin una idea de frase.
- **Qué no convence aún:** tras P8 dijiste que falta expresividad. Una línea plana por frase
  puede ser precisamente el límite.
- **Ámbito:** no dice que la dinámica no deba moverse dentro de una nota. Dice que aquel
  movimiento no respondía a ninguna intención.

### Caso 7 — Perseguir las medidas de la referencia (tomas v4 a v13)

- **Qué era:** diez versiones seguidas corrigiendo cents de vibrato, envolvente y nivel por nota
  hasta parecerse a la grabación.
- **Resultado:** las cifras mejoraban y ninguna te gustó. «Me sigue sin convencer en absoluto.
  Paramos aquí. Me he cansado».
- **Lo que sí funcionó después:** una prueba corta que cruzaba ligado, vibrato, capa y velocity
  encontró la causa (caso 1) de una vez. A partir de ahí, un cambio por toma y tu oído.
- **Ámbito:** es un caso sobre cómo trabajar, no sobre cómo debe sonar un violín.

---

## 3. Punto de partida actual

Toma «P8 trino». Tu valoración (27 nov): «Mucho mejor… todavía podemos mejorar más en
expresividad, pero por lo menos el sonido ya es limpio».

- Vibrato del patch activado en las líneas ligadas (caso 1).
- Dinámica en CC1 con las dos capas, una línea por frase; capa fuerte solo en las frases a menos
  de ~2,5 dB de la más intensa, techo 110. Expression fijo en 127 (caso 6).
- Arcos por zona de velocity, sin huecos dentro de la frase (caso 3).
- A tempo, con un adelanto fijo por tipo de unión: 70 ms arco, 110 ms dedo (caso 4).
- Sin portamento salvo que se pida (caso 5).
- Trino con notas de 70 ms y huecos de 5 ms.

Es un punto de partida para una línea cantabile con este patch. En otro carácter se parte de
los hechos de la sección 1 y de la intención del pasaje, no de esta lista.

## 4. Abierto

- **Expresividad**, que es lo que pediste después de P8. Candidatos: movimiento de dinámica
  dentro de notas largas con una intención concreta, Bow Emph. en notas elegidas, cambios de capa
  preparados.
- **Vibrato dosificable.** Hoy es todo o nada. El pitch bend sigue sin una prueba justa (caso 2).
- **Zonas de nivel desiguales** entre notas en la capa fuerte. Quedó sin decidir.
- **Mezcla de micrófonos** frente al Tree por defecto: sospecha sin probar.
- **Otros caracteres**: pasajes rápidos, marcados o détaché no tienen ningún caso todavía.
- **Viola y chelo solistas de SSO**: supongo que el hecho del caso 1 se repite, pero no está medido.
