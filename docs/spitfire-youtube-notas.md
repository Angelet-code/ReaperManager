# Spitfire en YouTube: notas para tocar nuestras librerías desde MIDI

Revisión del 26 nov 2026. Canal real: `https://www.youtube.com/@spitfireaudiollp` (la URL `@SpitfireAudio` da 404).
Método: transcripción de cada vídeo (botón «Mostrar transcripción»), leída entera o filtrada por palabras clave
(CC, velocity, legato, vibrato, expression, overlap…). No vi la pantalla ni oí el audio, así que:

- Lo que el presentador solo **muestra** en pantalla (por ejemplo, Expression al 100 %) no sale en el texto.
- Las transcripciones son automáticas y traen errores («85 and 27» = 85 y 127; «Saran» = Surround; «VA» = vibrato amount).
- Cada afirmación lleva `vídeo + minuto:segundo`. Los vídeos son de Spitfire salvo indicación.

Nuestras mediciones (null tests, nov 2026, citadas en `reference-audio/analysis/`) son la vara de medir: donde un
vídeo las contradice o las matiza, está en §8.

## 0. Resumen en diez líneas

1. **Las zonas de velocity que medimos son las de Spitfire.** El vídeo de 2016 de los Performance Legatos (mismo motor
   que SSO, programado por Andy Blaney y Blake) da: portamento < 20, dedo 20–85, arco 85–127; ataque < 10 = el de la
   larga, > 10 = spiccatos cada vez más duros (`dLvPstdnnSs` 0:46–2:41, 5:11–5:43).
2. **Hueco = frase nueva, solape = transición.** Con hueco, la velocity elige el *ataque*; con notas solapadas, elige el
   *tipo de transición* (`9omg6bNzr2A` 1:35–1:52). Spitfire recomienda siempre solapar (`dLvPstdnnSs` 1:22–1:46).
3. **Dynamics = CC1, Expression = CC11 (volumen), Vibrato = CC21.** Los tres juntos solo en `3kpdo1x4imU` 1:19; CC1 y
   CC11 por separado en `Pf9CKodeGFg` 3:46, `dLvPstdnnSs` 4:32 y `0uGmnhBMVMY` 18:41–18:49; CC21 en `V-SUU5cyjHY` 5:47.
   **Mute y Bow Emph. no tienen CC dicho en ningún vídeo**: nuestros CC16 y CC17 salen solo de nuestras medidas.
4. **Expression fijo es práctica de Spitfire**: Christian Henson lo fija al inicio de cada región MIDI
   (`B8vY_lGxq6o` 1:27–1:34) y en un pasaje de metal lo deja «all the way up» (`wtwQMlB1Gus` 19:30). Pero otros
   vídeos recomiendan moverlo para dar forma a la frase (§7).
5. **Bow Emph. suena a deslizador continuo en los vídeos, no a interruptor**: «añades más moviendo el deslizador a la
   derecha» (`s0Gacn4k5LQ` 4:09) y «busca tu punto dulce» (`3kpdo1x4imU` 22:27). Medimos un interruptor 64↔72. Hay
   que repetir la medida con una rampa.
6. **«Más rápido = runs»** se dice del violín solo (`s0Gacn4k5LQ` 3:16–3:21), y el vídeo de Chamber Strings añade que
   los runs salen con velocity < ~80 (`Q-M8ER_rtq4` 2:55–3:25). Nosotros medimos que el violín solo **no tiene
   runs**. Contradicción a comprobar.
7. **Flutter tongue en el extremo bajo de CC21** en trombón, oboe y flauta (`s0Gacn4k5LQ` 9:24–9:48,
   `V-SUU5cyjHY` 1:46). Coincide con nuestro «≤ 9 = frullato» en la trompeta.
8. **El ligado llega tarde: casi una semicorchea, más que una larga** (`CRZS3kWj_FI` 9:34–10:11). Coincide con
   nuestro adelanto de 0,145 s.
9. **El micro Close da el ligado más regular**: Spitfire programa cada micro por separado y quita los Outriggers
   cuando el desfase temporal es incompatible (`V-SUU5cyjHY` 7:19–8:15). Coincide con lo medido (Tree +18 ms, irregular).
10. **Mysteria, Rise & Hit, The Giant y Stradivari Violin no tienen vídeos en este canal** (§6).

## 1. SSO · actualización Solo Strings (violín, viola, cello)

### `s0Gacn4k5LQ` · «Spitfire Symphony Orchestra Solo Strings Update [Walkthrough]» · 6 feb 2025 · 11:56

Presenta Paul Thomson. [Enlace](https://www.youtube.com/watch?v=s0Gacn4k5LQ). Lo ya resumido en el encargo no se repite;
estos son los detalles con minuto:

| Min | Qué dice |
|---|---|
| 0:19–1:07 | Actualización gratuita para quien tenga SSO. Son las grabaciones de 2010–11 de Andrew Haveron (violín), Bruce White (viola) y Caroline Dale (cello), el antiguo «Spitfire Solo Strings», retirado «around 2015» al salir la librería nueva (la fecha es la que dice Paul; los vídeos de la librería nueva, la de §3, son de 2018). Andy y Blake las reprogramaron sobre los multipista. Solo Violin 2 se deriva del 1. |
| 2:02–2:17 | Con solo el micro Close: «tight and quite dry», con una pizca de sala detrás. |
| 2:42 | «Very smooth across the dynamic range and also across the timbre range». |
| 2:49–3:21 | «Most of it just happens as you're playing»: tocar más fuerte = ataque más Marcato; las cortas tienen varios tipos de ataque; tocar más rápido = runs. |
| 3:25 | Fader Mute: modela una sordina. |
| 3:46–4:43 | Bow emphasis: el «little blip» de un cambio de arco oculto en una frase ligada, o de una nota nueva que se quiere enfatizar. «It's on a CC so you can control it in real time». «We would default it off, and you add more of it by moving the slider to the right». «A slight interruption in the flow». |
| 4:43–5:36 | Patch All Techniques: longs polifónicos, spiccato, staccato más pausado, pizzicato, armónicos cortos. |
| 7:19 | La viola y el cello también tienen Bow Emphasis. |
| 8:46 | **El cello no tiene staccato** («the only admission»). |
| 9:15–9:48 | Trombón (reprogramado) con mute; flutter tongue «at the bottom of the vibrato range» en trombón y oboe. |
| 10:28–11:02 | El violín 1 está reprogramado («lots of improvements under the hood») y los demás Performance «touched up». |

No se dice ningún número de CC y no se nombra el vibrato del violín solo. Que el presentador tenga Expression al 100 %
es observación visual del usuario: la transcripción no lo recoge.

## 2. SSO · resto de patches (Performance legatos, Dynamics/Expression, vibrato, Bow Emph., ataque e intervalo, micros)

### `4H-3YrqvyjU` · «OUT NOW: Spitfire Symphony Orchestra» · 22 feb 2024 · 47:45

[Enlace](https://www.youtube.com/watch?v=4H-3YrqvyjU). Walkthrough de lanzamiento de la edición actual (nueva UI, Performance patches reprogramados).

- **1:09–1:16**: «Expression is an overall volume control; Dynamics controls the dynamic that the players are playing at;
  and the vibrato [controls] the intensity of the vibrato».
- **1:24–2:19 · Play Guide** (el panel que dice qué se está disparando):
  - ataque: velocity baja = *tenuto*, media = *staccato*, alta = *marcato* (1:32–1:47);
  - intervalo: baja = *portamento* («nice finger slide»), media = legato de dedo normal, alta = «strong bow change» (1:47–2:13).
- **2:19–2:43 · Locks**: pasando el ratón sale un candado que bloquea un ataque o un intervalo concretos. Sirve «if I've got a
  keyboard that's not very responsive». Hay un indicador de vibrato de «non-vib» a «molto vib».
- **5:48–6:21 · Curva de velocity**: se puede cambiar la respuesta del teclado (shelf, exponenciales o dibujada).
  Las zonas que medimos valen para la curva por defecto.
- **7:44–8:17 · Celli**: bloquear el ataque *tenuto* y «el intervalo que mejor funciona para runs rápidos» evita los
  tránsitos «jagged».
- **12:05–13:57 · Trompeta**: flutter tongue, control de mute, vibrato muy ancho «almost mariachi» arriba del todo,
  non-vib clásico en dinámica baja. «With the performance patches it just works out what you're doing and 99 % of the
  time you just have to play».
- **14:07–14:40**: hay patch Solo, a2 (dos jugadores) y a6, todos jugadores distintos para apilar.
- **45:18–46:40 · Mapeo por articulación** (Cmd/Ctrl-clic en el nombre): cambiar por rango de CC, keyswitch, velocity,
  canal MIDI o **play speed**. También «CC map to velocity» (controlar la velocity por CC) y reset de round robin por
  transporte o por keyswitch.

### `9omg6bNzr2A` · «Paul Thomson examines Andy Blaney's SSO demo» · 7 mar 2024 · 11:42

[Enlace](https://www.youtube.com/watch?v=9omg6bNzr2A). **El vídeo más útil**: Spitfire enseña cómo programó el MIDI su propio compositor.

- **0:15–0:24**: en el cello Performance «you can alter the way the notes are attacked and bowed, the legato transitions
  especially, just by changing the velocity».
- **1:35–1:52**: «Between this note and this note there's a gap: the engine senses this is a **new phrase**, so the
  velocity is going to determine what type of **attack** the new phrase starts with, as opposed to here in the middle of
  a phrase where you have velocity determining what type of **transition**, a bow transition for example as opposed to
  a finger transition».
- **2:07–2:23**: pone velocities por nota en *todas* las partes: «really elevates the whole performance».
- **3:34–3:57**: los controladores de Andy: la velocity marca las notas de ataque duro y modela el recorrido hacia
  ellas; «the **modulation gradually rising**; the **expression** used as a kind of additional volume control just to
  shape without changing the timbre of some of those longer notes».
- **9:34–10:02** (trompas): CC1 sube gradual «through the timbre change of the instrument»; Expression «just pulls off at
  the end to fade out»; la velocity decide el ataque de cada staccato.
- **10:16–11:04**: «very little tweaking required»; se puede retocar el MIDI para moldear frases y ataques.

### `3kpdo1x4imU` · «How to Use Spitfire Symphony Orchestra» · 26 ago 2025 · 26:13

[Enlace](https://www.youtube.com/watch?v=3kpdo1x4imU). Presenta el compositor Masahiro Aoki, en el canal de Spitfire.

- **1:19**: «CC1 controls Dynamics, CC11 controls Expression, CC21 controls Vibrato». Mute: fader (1:30).
- **2:18–2:42**: «Dynamics, CC1, controls the intensity of the sound. CC11, Expression, controls the overall volume. CC21,
  Vibrato, controls the depth and intensity of the vibrato».
- **2:55–3:17**: «the **legato speed tracks the speed of your keyboard playing**, changing dynamically»; sigue pasajes de
  cualquier velocidad. Los locks evitan portamentos y ataques fuertes no deseados (3:17–3:38).
- **3:55–4:43 · Micros por patch**: Close, Tree, Ambient, Outrigger y **Leader** (solo cuerdas, pegado al principal:
  «the most detailed mic»). Close da «more bite»; Ambient, más sala; Outrigger, par ancho.
- **21:11–22:29 · Solo Strings**: violín 1, violín 2, viola y cello. Dynamics + Vibrato + Expression se combinan. El
  slider de Bow Emphasis «was at maximum just now»; a cero «the slight pause or breath of the bow change is no longer
  expressed»; al subirlo vuelve «that preparatory motion of connecting notes». «Try finding a sweet spot».
- **25:03–25:47**: mapeo por rango de CC (por ejemplo, CC1 0–32), por velocity, por canal MIDI y por play speed.

### `Pf9CKodeGFg` · «SSO Discover: Getting Started with Paul Thomson» · 11 nov 2025 · 24:36

[Enlace](https://www.youtube.com/watch?v=Pf9CKodeGFg). Edición gratuita Discover (patches reducidos, mismo motor).

- **3:36–4:07**: Ctrl-clic sobre un control muestra qué CC tiene asignado: «dynamics is assigned to CC number one». También
  hay release, tightness de cortas y Expression («kind of like an overall volume control, sometimes quite useful»).
- **4:59–5:57 · Dynamics y VA por separado**: con la dinámica arriba y solo el vibrato abajo, «the players are not
  playing any vibrato at all and it has a very still quality»; al subir, «the sound starts to bloom». Combinado con
  Dynamics «brings real musicality to every single phrase».
- **8:42–10:08 · Solo Violin Performance** (aquí con rango restringido): pone los intervalos entre notas mantenidas; una
  nota corta da una corta tensa; mute modelado (9:24–9:34); controles de dinámica y vibrato; «a **bow emphasis control**
  which gives you that really exaggerated change between the notes» (9:36–9:44); locks y vibrato mostrado en pantalla.
- **13:01–13:09** (tuba): «if you play harder you get a longer note at the end» en el multi-tongue.

### `V-SUU5cyjHY` · «Check out this new SSO update!» · 14 dic 2022 · 13:08

[Enlace](https://www.youtube.com/watch?v=V-SUU5cyjHY). Actualización gratuita de Symphonic Woodwinds/Brass: Flute Solo y
Trumpet Solo con «Total Performance». Importa por la trompeta y por el sistema de micros.

- **1:37–1:58**: «crossfade between the dynamics and between the vibrato **at the same time**». Flutter tongue «at the
  bottom of the vibrato layer». Legatos trillables.
- **2:38–3:49 · Ataque**: dinámica/velocity baja = tenuto, media = staccato; **staccatissimo lo dispara la velocidad de
  ejecución** (no la velocity); arriba = marcato.
- **4:05–5:14 · Legato**: segunda nota a velocity más baja = ligado sin lengua; más fuerte = «tongued», ataque mayor en
  la nota destino. Tocar rápido = «fast legato mode».
- **5:47**: «cc21 is our default vibrato control».
- **11:07**: si al tocar rápido se cuelan marcatos sueltos, bloquea el ataque en la zona media (staccato).
- **7:19–8:15 · Micros**: la trompeta lleva CTA pero **no CTAO**: el desfase temporal al alejarse del Tree «becomes
  incompatible with the programming of the other mics». «Each mic has its own programming… you can't just program one
  set and copy it over to every other mic».

### `dLvPstdnnSs` · «Walkthrough: Spitfire Symphonic Strings Performance Legatos» · 30 nov 2016 · 7:04

[Enlace](https://www.youtube.com/watch?v=dLvPstdnnSs). Presenta Oliver (Spitfire). Es de la librería antigua, pero el motor de
legato es el mismo, y es la **única fuente con rangos numéricos**:

- **0:25**: cinco juegos de transiciones por instrumento, «velocity and speed dependent».
- **0:46–1:08**: legato de dedo (*finger slur*), el arco no cambia: **velocity 20–85**.
- **1:22–1:46**: «I can't stress enough how important it is to **overlap** your MIDI information… otherwise you won't
  trigger the legato transition».
- **1:46–2:13**: legato de arco: **85–127**, «slightly more attack to each note… more detached».
- **2:13–3:04**: portamento por debajo de **20**. En Kontakt (Transform, Change velocity) se puede fijar la velocity a ~15.
- **3:04–3:18**: *fast legato*, grabado a un tempo mucho más rápido, para spiccato y pasajes rápidos.
- **3:38–4:09**: *runs*: automático según velocidad de ejecución y velocity. «Play as fast and light as possible so you
  don't trigger the bow legato».
- **4:16–4:48**: «the velocity doesn't control the dynamics or the volume»: eso es CC1, por defecto.
- **4:55–5:11**: Expression es el volumen global: «never leave it all the way down… the instrument starts from basically
  no sound, which is not realistic; a string player always has a tiny bit of attack».
- **5:11–5:43 · Ataques por velocity**: «anything below 10 is the natural attack of the long»; por encima, 3–4 spiccatos
  cada vez más agresivos, con 6 round robins cada uno.
- **5:51–6:19**: vibrato vs non-vib: con vibrato suena algo más fuerte y expresivo.

### `Q-M8ER_rtq4` · «Spitfire Chamber Strings: Performance Legato Update» · 28 sep 2016 · 9:49

[Enlace](https://www.youtube.com/watch?v=Q-M8ER_rtq4). Paul Thomson; programación de Andy y Blake. Mismo motor.

- **1:36–2:00**: hasta cinco ataques. Con velocity muy baja sale «the natural attack of the long at its mod wheel dynamic».
- **2:08–2:30**: más fuerte = ataques más agresivos y **vibrato más impulsivo** que «changes according to your playing and
  also according to the level of the mod wheel».
- **2:30–3:25**: el patch lee la velocidad de ejecución. **Dos tipos de legato rápido**: *runs legato* cuando tocas
  suave, «roughly below sort of 80»; si tocas más fuerte, una transición más agresiva. Valen para notas de gracia, runs y
  trinos.
- **4:13–4:38**: arreglo del comportamiento al pasar de una octava.

### Vídeos de SSO sin información de control
`ozI_2uMALbM` (SSO Professional, 2021, visión general; solo 12:28: el micro Leader «brings out a little bit more
vibrato… like laying a solo violin over the string section»), `Tvm-xyK0mVM` (Symphonic Collection 2017, solo repite
CC1 = dynamics, CC11 = expression, vibrato aparte, 2:03–2:11), `USGK1mlBtbY` (SSO Discover, flujo de trabajo, 2025).

## 3. Spitfire Solo Strings (la «LLP», 2018–19)

No es lo mismo que la actualización de SSO de §1: esta es la librería de 2018 (tres violinistas, entre ellos Jack Lee Beck
en el Virtuoso Violin, más un First Desk, viola, cello y contrabajo). Ninguno de estos vídeos da el número de CC.

- `TrfLMX_af_k` «Walkthrough» · 8 jun 2018 · 16:58. **1:46–1:52**: «dynamics… on the **mod wheel** and the vibrato…
  from a **slider** CC control». **3:44–4:23**: el *progressive long* arranca sin vibrato y lo mete poco a poco; «a very
  natural sound… more useful than trying to crossfade between the two». **5:56–6:23**: el First Desk, aun a molto, es
  más contenido, estilo «leader of the orchestra», no solista de sala.
- `4KpK_vE5lBA` «Legato Walkthrough» · 13 jul 2018 · 4:13. **0:49–1:12**: velocity muy suave = portamento; media =
  fingered; dura = «a really clear bow change… more accented demarcation». El legato es la muestra de transición entre
  longs. Hay crossfade non-vib/vib y capas de dinámica. Micros Close, Tree, Ambient.
- `5f0bKX5MFk0` «Virtuoso Violin Total Performance» · 11 oct 2018 · 5:05. **1:11–1:37**: tocar muy suave = ataque
  original; un poco más fuerte = spiccato round robin. **1:37–2:31**: slider de vibrato de non-vib a molto y luego sube
  la velocidad del vibrato; en el extremo bajo, tremolo. **2:42–3:15**: dinámica de «breathy» a ff. **3:33–3:47**:
  trinos de segunda menor o mayor detectados y sustituidos por la grabación.
- `W4NAIDGP5EU` «Cello Total Performance» · 17 oct 2019 · 5:29. **1:02–1:51**: la parte baja del slider de vibrato da
  pizzicato (velocity fuerte = snap Bartók), un poco más arriba tremolo, luego non-vib → vibrato gentil → molto y
  velocidad creciente. **2:13–3:07**: velocity muy suave = portamento; sube = fingered; sube = bowed; tope = el «bouncing»
  del cello a volumen muy alto. **4:29–4:57**: «takes the minimum of controllers… dynamics, then the vibrato slider
  controls pretty much everything else, and the velocity controls the transitions and the dynamic of short notes».
- `pOu4FBlipow` «In Action» · 15 jun 2018 · 15:12. **5:27**: los longs llevan el vibrato grabado: «you don't have to
  program the vibrato yourself».

## 4. Albion ONE

Poca información de control; es un material de capas dinámicas por velocity y CC1.

- `wexjEdIq2_E` «Albion One update» · 8 ago 2024 · 8:50. La transcripción está doblada al coreano. Grabaron cuerdas
  grandes y tres secciones de metal para la **capa de dinámica más alta**; hay patches XL de metal (12 trompas, 8
  trompetas, 4+4+3 trombones, 2+1 tubas). **7:22–8:08**: variantes «Unlayered»: la capa superior queda separada; en el
  patch normal «están algo mezcladas para evitar variaciones extremas».
- `NYeueWLYboY` «How to Get Started with Albion One» · 28 dic 2021 · 40:51. Solo anécdotas de uso: CC1 (mod wheel) y
  CC11 para «pulsar» dentro y fuera (16:24).

## 5. Hans Zimmer Percussion (Kickstart)

- `ZO1xC68KIyY` «How It Works» · 26 sep 2017 · 7:14 (soporte de Spitfire). **3:53**: «CC based velocity»: la capa de
  dinámica se controla con CC1 en lugar de la velocity. **2:41**: nueve round robins por capa de dinámica. **4:18–4:34**:
  reset de round robin por keyswitch o «reset on transport» (misma interpretación en cada reproducción). **4:42**:
  Dynamics = capas, Expression = volumen sencillo. **4:49**: Releases es específico de los roll (por defecto trae la
  cola de sala; bajarlo apaga antes, útil en rápidos). **5:14**: **Response**. **5:46**: Boom (paso bajo) y Crack (paso
  alto). **6:03**: micros Close, Room, Surround.
- `zaXhe-v8xL4` «Walkthrough» · 21 sep 2017 · 17:35. **3:06**: los micros se pueden automatizar por CC. **5:44–7:07**:
  Hans graba un golpe muy suave porque da la respuesta de frecuencia más ancha; **Response** al mínimo hace que las
  capas suaves suenen al volumen de las fuertes sin dejar de ser esas capas. **7:16–7:33**: los golpes fuertes hacen
  sonar más la sala. No hay vídeo propio de HZ02 (Los Ángeles) en el canal.

## 6. Librerías sin vídeos en el canal

- **Mysteria**: la búsqueda del canal responde «no incluye contenido que coincida».
- **Rise & Hit**: nada. (La búsqueda «Rise» devuelve solo cosas no relacionadas.)
- **The Giant**: solo salió «Spitfire Walkthrough – Trailer Giant vol.1» (`XdUSr84Do2k`), que **no abrí** porque no
  parece ser esta librería. Si «The Giant» es de otra marca, entonces tampoco está aquí.
- **Stradivari Violin**: ningún resultado. No es una librería de este canal.

## 7. Vídeos generales de programación MIDI (Christian Henson y otros)

- `7Vxj4ghJHtY` «The Secret to Orchestral Programming» · 21 nov 2020 · 29:57.
  - **3:16–4:56**: las cortas funcionan como un teclado (capa por velocity); las largas, con CC1, mezclan las capas que
    suenan siempre: «three notes, nine voices».
  - **6:46–7:19**: Expression «is kind of like volume, a way of balancing your instrument against the rest of the section;
    dynamic control literally controls the dynamic recordings». La combinación da «the most bandwidth».
  - **8:09–9:14**: error clásico: fijar el nivel sin estar grabando. «Always give it a wiggle»: escribe el valor inicial
    de CC1 y CC11.
  - **11:31–11:55**: los cortes del controlador suenan a glitches: arréglalos. «Every note is shaped».
  - **13:18–13:51**: parar una nota de golpe es «a real tell of bad orchestral programming»; se afloja con un bisel.
  - **22:46–24:35**: «fight»: grabar CC encima de CC existente se pelea; dibuja con el lápiz y suaviza. Trata Expression
    «like a monophonic control».
- `CRZS3kWj_FI` «Legato: Unlock the Secret of Orchestral Programming» · 2 mar 2021 · 22:54.
  - **2:13–2:36**: los legatos no admiten acordes; son «the bits that happen between the notes: a sample is inserted
    between the notes you're changing from and to».
  - **5:57–6:25**: las notas deben **conectarse** para que el sampler sepa de qué nota viene y a cuál va.
  - **6:58–8:31**: no cuantices los legatos: queda muy atrás y crea separaciones «lumpy». Usa la función «legato» del DAW
    (iguala el final con el inicio siguiente) y luego solapa.
  - **9:34–10:11**: «the **lag is even longer on legatos than on longs**, because there's a whole bunch of calculations
    going on… almost a 16th out… certainly a 32nd now».
  - **13:23–14:18**: voces autónomas: borra la expresión idéntica y dibuja una distinta para cada voz.
- `0uGmnhBMVMY` «10 Golden Rules of Orchestral Programming» · 9 sep 2020 · 1:02:59.
  - **14:35–15:27**: MIDI Expression = «balance the instrument against the rest of the band; it's basically volume»;
    Dynamics = crossfade de grabaciones, con cambio tímbrico. Él usa ambas por «bandwidth».
  - **17:49–19:06**: da un «wiggle» al inicio de la pieza. CC1 = dinámica por defecto, CC11 = expression. El error es
    ordenar los faders por número de CC: pon la dinámica en el que más control tienes.
  - **29:58–30:56**: no cuantices del todo («maybe 50 %»), arrastra las notas por delante del pulso y aplica pre-delay;
    «you can go mega». Vale también para largas suaves como flautandos, que tardan en sonar.
- `B8vY_lGxq6o` «IMPORTANT Orchestral Programming Tips» · 28 sep 2023 · 40:07 (BBCSO).
  - **1:18–1:34**: «I'm using the modulation control and also the vibrato control to add as much musicality as I can… Expression
    is here but it's just **to set the expression; I do that at the beginning of every MIDI region**, so wherever you
    start in the session you've got the right playback volume».
  - **2:42–3:34 y 6:05–7:06**: un solista (Virtuoso y First Desk) se **toca aparte** encima de la sección, con su propia
    pasada de modulación y vibrato: «it's not copying and pasting; it's really important that you play separately».
    Un toque de portamento de vez en cuando (6:05).
- `wtwQMlB1Gus` «Orchestral Programming: Day One» · 21 oct 2018 · 26:00. **19:21–19:30**: «let's feed in this modulation…
  keep this warm moving chocolaty feel, **expression all the way up**». **10:34**: las cortas usan velocity, no el
  controlador de dinámica.
- `bZ5oNh9PWoE` «How To Create Amazing Orchestral Mockups» (BBCSO Pro, #ONEORCHESTRA) · 28 jul 2021 · 36:00. **5:58–6:29**:
  CC1 y CC11; «expression is essentially just volume, so you've got to be careful… use it to help the phrases».
  **6:36–7:34**: comparan Expression con movimiento frente a «all at the top… more static» y se nota. **11:01**: casi
  todo en patches legato si se busca realismo.
- `Lypg2OAfw0M` «How to Program Realistic Sounding Strings: Part 2, Symphonic» · 23 dic 2016 · 40:50. **3:46–3:53**:
  faders: dinámica, expression y vibrato, en ese orden. **12:16–13:02**: los **release triggers de las largas suenan
  bastante más bajos que los de las cortas** porque el músico no corta en seco, hace un diminuendo; por eso conviene
  sacar largas y cortas por buses distintos.
- `pp1L4-EJCLA` «The Key to Realistic-Sounding Performances: Articulations» · 20 may 2021 · 6:29 (Abbey Road One). Una
  articulación por instancia; keyswitches desde C-1; alternar articulaciones por rangos de velocity.

UACC/CC32: el buscador del canal no devolvió ningún vídeo dedicado y no lo vi en los que leí.

## 8. Qué contradice o matiza nuestras mediciones

| # | Afirmación del vídeo | Nuestra medida | Veredicto y prueba |
|---|---|---|---|
| 1 | «Very smooth across the dynamic range and also across the timbre range» (`s0Gacn4k5LQ` 2:42) | CC1 es ganancia pura de 1 a 84, con un cambio de capa duro 84–86; dentro de la capa A el brillo no cambia | **Posible contradicción.** Puede referirse a la capa B o al conjunto. Prueba: barrido lento de CC1 1→127 sobre una nota larga y medir el centroide espectral. |
| 2 | «As you play faster you get the runs» (`s0Gacn4k5LQ` 3:16–3:21); runs con velocity < ~80 (`Q-M8ER_rtq4` 2:55–3:25) | El violín solo no tiene runs: un solo juego de transiciones | **Contradicción.** Prueba: legato rápido a IOI 80–150 ms con velocity 40, 70 y 100, y comparar la transición con la de un legato lento. |
| 3 | Bow Emph. es un deslizador: «add more of it by moving the slider to the right» (`s0Gacn4k5LQ` 4:09); «find a sweet spot» (`3kpdo1x4imU` 22:27) | Interruptor entre 64 y 72, leído en cada note-on; a 127 el cambio de arco llega +60–100 ms más tarde | **Probable contradicción.** Prueba: CC17 = 0, 64, 72, 90, 110, 127 sobre el mismo cambio de arco; medir retraso y amplitud del blip. |
| 4 | CC21 es continuo: «from non-vib to molto vib» (`4H-3YrqvyjU` 2:43–2:51), «crossfade» (`V-SUU5cyjHY` 1:37–1:46), «the sound starts to bloom» (`Pf9CKodeGFg` 5:17–5:49) | En el violín solo es un interruptor 64/65 (dos muestras, sin fundido). En la trompeta, fundido entre 40 y 64 | **Compatible.** Todos los vídeos hablan de violines de sección o de viento. Ninguno describe el vibrato del violín solo con CC21. Confirma que cada patch tiene su mapa. |
| 5 | Solapar las notas siempre (`dLvPstdnnSs` 1:22–1:46; `CRZS3kWj_FI` 5:57–6:25) | Huecos de hasta 40–50 ms siguen ligando; con 60 ms ya es ataque | **Matiz.** No contradice: hay una ventana de legato de ~55 ms. Los vídeos dan la regla segura. |
| 6 | El ligado llega casi una semicorchea tarde (`CRZS3kWj_FI` 9:34–10:11) | Adelanto de ligado único de 0,145 s | **Coincide.** A 120 BPM, una semicorchea son 125 ms. |
| 7 | Zonas: portamento < 20, dedo 20–85, arco 85–127; ataque < 10 / > 10 (`dLvPstdnnSs`) | 1–19 / 20–84 / 85+; ataque suave 1–9 y acentuado 10+ (80 +3 dB, 110 +8…+14 dB) | **Coincide.** Diferencia de un punto en el borde del dedo y el arco (85). Solo comprobar 84↔85. |
| 8 | Bow Emph. está «on a CC» pero sin número (`s0Gacn4k5LQ` 4:03); Mute es un fader sin número (3:25) | CC16 (Mute) y CC17 (Bow Emph.) | Sin contraste posible con vídeos. Ctrl-clic sobre el control en Kontakt muestra el CC asignado (`Pf9CKodeGFg` 3:36). |
| 9 | Flutter tongue en el extremo bajo del vibrato (`s0Gacn4k5LQ` 9:24–9:48) | Trompeta: CC21 ≤ 9 = frullato | **Coincide.** |
| 10 | La velocity «doesn't control the dynamics» (`dLvPstdnnSs` 4:16) | Dentro de una zona, la velocity no cambia un ligado | **Coincide.** |

Nada de lo medido queda refutado de forma firme. Los puntos 1, 2 y 3 son los que merecen repetirse.

## 9. Qué cambia para nosotros (reglas comprobables)

Cada regla lleva su fuente y una prueba. Las marcadas ✔ (R1 y R13) ya coinciden con nuestras medidas y solo se registran.

**R1 ✔ Velocity = geometría de la nota, nunca dinámica en longs.** Con solape, elige transición: 1–19 portamento,
20–84 dedo, 85–127 arco. Con hueco (≥ ~60 ms), elige ataque: 1–9 = el de la larga, 10+ = ataques cortos cada vez más
duros. (`9omg6bNzr2A` 1:35–1:52, `dLvPstdnnSs` 0:46–5:43). Prueba pendiente: 84 frente a 85.

**R2 Expression fijo al máximo es una práctica legítima, no un truco.** Fuentes a favor: se fija una vez al inicio de
cada región (`B8vY_lGxq6o` 1:27–1:34), «expression all the way up» en un pasaje (`wtwQMlB1Gus` 19:30), se usa solo
«to shape without changing the timbre» (`9omg6bNzr2A` 3:42–3:50). En contra: la sección BBCSO lo mueve y dice que fijo
arriba suena «static» (`bZ5oNh9PWoE` 6:36–7:34); Henson lo combina con CC1 por «bandwidth». Prueba A/B (oído, el
usuario): el mismo pasaje con CC11 fijo a 127 y con una curva de forma suave de pocos dB (el margen útil que mide CC11).

**R3 Escribir el valor inicial de CC1, CC11 y CC21 antes de la primera nota de cada región y antes del pre-roll.**
(`7Vxj4ghJHtY` 8:09–9:14, `0uGmnhBMVMY` 17:49–18:34, `B8vY_lGxq6o` 1:27). Ya medimos que en frío la 1.ª ligada llega
+60 ms tarde; esto es la versión Spitfire del «calentamiento». Prueba: render en frío con y sin los eventos iniciales.

**R4 Vibrato y dinámica son dos ejes, no uno.** Spitfire los trata como ejes independientes que se «combinan para dar
musicalidad» (`Pf9CKodeGFg` 4:59–5:57). Pero la práctica clásica es non-vib en dinámica baja (`4H-3YrqvyjU` 13:08–13:20) y
el vibrato entra después del ataque. Para el violín solo (CC21 interruptor 64/65): CC21 ≤ 64 (sin vibrato) en notas
con CC1 bajo y al inicio de nota, ≥ 65 solo tras la entrada y nunca a mitad de nota; para el vibrato continuo, pitch
bend (ya hecho). Prueba: comparar con la curva de vibrato de la referencia (Pachelbel).

**R5 Esperar +level al encender el vibrato.** Las muestras con vibrato suenan algo más fuertes y expresivas
(`dLvPstdnnSs` 5:51–6:19) y, en nuestras medidas, 6–8 dB más brillantes en notas sueltas. Compensar con CC11 solo si
hace falta; no con CC1 (cambia de capa).

**R6 Runs: probar el violín solo con velocity < 80 y IOI corto antes de usar spiccato como sustituto.** Spitfire dice
que los runs salen de velocidad + velocity baja (`Q-M8ER_rtq4` 2:55–3:25, `dLvPstdnnSs` 3:38–4:09, `s0Gacn4k5LQ`
3:16–3:21). Nosotros medimos que no hay runs en el violín solo. Si la prueba lo confirma, documentar que ese patch es
la excepción y que el spiccato de All Techniques es el camino (como ya hacemos en Bach).

**R7 Bow Emph.: medir como rampa, no como interruptor.** Si CC17 = 72, 90, 110 y 127 dan efectos distintos, el
deslizador es continuo y Spitfire manda «find a sweet spot» (`3kpdo1x4imU` 22:27). Usarlo por nota: 0 en legato normal,
más alto solo en el cambio de arco que se quiere marcar y en la nota que abre una frase. Recordar el retraso +60–100 ms.

**R8 Solapar siempre; no cuantizar los legatos; el ligado llega tarde.** Entre notas del mismo fraseo, solape o hueco
de 40 ms como máximo (con 60 ms ya es ataque) y mantener el adelanto de 0,145 s en el generador (`CRZS3kWj_FI`
5:57–10:11). La regla de Spitfire (solapar) es la segura; nuestra ventana de ~55 ms es el margen.

**R9 Micro Close para solistas con ligado rápido.** Spitfire programa cada micro por separado y el desfase temporal del
Tree/Outrigger estropea el timing (`V-SUU5cyjHY` 7:19–8:15). Sigue siendo lo que mejor mide: Close 1/0/0. Si se quiere
ambiente, añadir reverb de bus, no micros.

**R10 Los locks de la Play Guide no son MIDI, pero se pueden usar una vez.** Bloquear «tenuto start» + «finger» es la
solución oficial para runs sin saltos (`4H-3YrqvyjU` 7:52–8:17, `V-SUU5cyjHY` 11:07). Prueba: si el usuario fija un lock
a mano en Kontakt para el pasaje rápido del violín, medir si los ligados dejan de saltar a «arco». Con la opción
«CC map to Velocity» (`4H-3YrqvyjU` 46:22) habría otra vía por CC, no probada.

**R11 Finales de nota con bisel, no en seco.** «Always diminuendo at the end; musicians never stop dead» (`CRZS3kWj_FI`
4:37, `7Vxj4ghJHtY` 13:18). Los release triggers de las largas son más bajos que los de las cortas a propósito
(`Lypg2OAfw0M` 12:16–13:02). Compatible con nuestra regla «sin crescendo final por defecto»: aquí se trata de no cortar
el CC1/CC11 en seco, no de añadir una rampa.

**R12 Solista encima de sección = pasada aparte, con su propio CC.** (`B8vY_lGxq6o` 2:42–7:06; `CRZS3kWj_FI`
13:23–14:18). En nuestro generador: pista distinta, CC independiente por voz (ya lo hace el RNG por pista).

**R13 ✔ Metal y viento: flutter tongue en CC21 bajo; CC21 es continuo.** Trompeta: ≤ 9 frullato, 40–64 fundido, 100 fijo
(ya medido); coincide con Spitfire. Trompeta por velocity: staccatissimo lo dispara la **velocidad de ejecución**, no la
velocity (`V-SUU5cyjHY` 2:49–3:05); entradas a velocity 5 (tenuto) ya aplicadas.

**R14 Percusión Hans Zimmer: usar el volumen de la capa, no CC11.** Response al mínimo para que los golpes suaves
suenen como los fuertes (`zaXhe-v8xL4` 5:44–7:07); «reset on transport» activo para render repetible
(`ZO1xC68KIyY` 4:26–4:34); no usar CC1 para dinámica salvo que «CC based velocity» esté marcado (`ZO1xC68KIyY` 3:53).

**R15 Albion ONE: dinámica por velocity en cortas, CC1 en largas.** Las variantes «Unlayered» dejan la capa superior
separada; úsalas solo si el patch normal se oye «blended» (`wexjEdIq2_E` 7:22–8:08).

Pruebas de mayor valor para REAPER, en este orden: R6 (runs), R7 (CC17 en rampa), tabla §8 filas 1 y 3, R3
(valores iniciales) y R10 (lock a mano). Ninguna se ha ejecutado: este documento solo recoge lo dicho en los vídeos.

## 10. Vídeos revisados y saltados

**Leídos (transcripción completa o por capítulos relevantes):** `s0Gacn4k5LQ`, `4H-3YrqvyjU`, `9omg6bNzr2A`,
`3kpdo1x4imU`, `Pf9CKodeGFg`, `V-SUU5cyjHY`, `dLvPstdnnSs`, `Q-M8ER_rtq4`, `TrfLMX_af_k` (primera mitad),
`4KpK_vE5lBA`, `5f0bKX5MFk0`, `W4NAIDGP5EU`, `pOu4FBlipow`, `wexjEdIq2_E`, `ZO1xC68KIyY`, `7Vxj4ghJHtY`, `CRZS3kWj_FI`
(hasta 14:18), `pp1L4-EJCLA`.

**Leídos solo por filtro de palabras clave:** `ozI_2uMALbM`, `Tvm-xyK0mVM` (primeros 3 minutos), `NYeueWLYboY`, `zaXhe-v8xL4`,
`bZ5oNh9PWoE`, `USGK1mlBtbY`, `Lypg2OAfw0M`, `0uGmnhBMVMY` (reglas 3 y 4), `B8vY_lGxq6o` (cuatro tramos),
`wtwQMlB1Gus`.

**Saltados:**
- Marketing o sin información de control: `8EyzucWUrd0` (intro SSO Discover, 0:37), tráilers, «Behind the Curtain»
  (`4tLZ2Cuk1qs`), «Where to start when writing music?» (`TQBk8jQsU6s`), el Queen's Gambit (`H901SWAyhio`).
- Otras librerías que el usuario no menciona: Appassionata (`FJPerMr8x9I`, `89mO0eV0wiI`), Motif Brass (`QDypk45rqbo`),
  BBCSO (`pwiLvezaWWg`, `AxZNWLPpAR4`), Alternative Solo Strings (`j1WHHaS4X2k`, `9zg0m1mw7d4`).
- Posiblemente útiles, **sin leer**: `JBUrBtclD5Q` (Part 1, Chamber Strings), `llAOiYymrq0` y `433-i_ky8fQ` (HZ Percussion
  Professional y comparación de mezclas), `q3UAS6KqJPk` (Albion ONE «All you need»), `5MVixinIAL0` y `eyLDTvAePGo` (mockups
  antiguos), y los clips cortos sin identificador de las Shorts de Andy Blaney y Lucy Hayes.
- `XdUSr84Do2k` («Trailer Giant vol.1»): no abierto, ver §6.

Release o actualización que cambia cómo se comporta un patch: SSO Solo Strings (6 feb 2025, violín 1 reprogramado y solo
violín 2 nuevo); Symphonic Woodwinds/Brass Total Performance (14 dic 2022); Albion ONE (8 ago 2024, capa de dinámica más
alta y variantes «Unlayered»).
