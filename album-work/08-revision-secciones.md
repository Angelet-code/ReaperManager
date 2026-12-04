# EL ATLAS DE LA ÚLTIMA LUZ
## 08 — Revisión de la entrega por secciones

**Veredicto: 0 bloqueantes objetivos antes del render completo.** Se autorizan el **render completo y los renders por movimientos como material de trabajo**. No se aprueba todavía un máster final: hacen falta las métricas de esos archivos y la escucha humana.

**Alcance.** Se revisaron `qa/section-metrics.json`, `out/validation.json`, `out/score-summary.json`, los criterios de 05/06/07, los jobs de las secciones comparadas, el código de análisis y el MIDI del redoble corregido. No se ejecutó REAPER, no se modificó ningún archivo de producción y **no se afirma haber escuchado el audio**.

# 1. Integridad y alcance de las métricas

- **36/36 secciones**, WAV estéreo a **48 kHz**, con cola de **1,5 s ±0,002 s** y duraciones escritas coherentes con los jobs.
- `validation.json` conserva `PASS_STATIC`, **78/78 checks**, `errors=[]`; la estructura sigue en **386 compases / 898,545455 s**.
- RMS activo por sección: **−36,387 a −24,147 dB**. Pico sample por sección: **−22,134 a −5,695 dBFS**.
- **0 muestras con |sample| ≥0,999** y `clippingSections=[]`. El máximo, IV.climax, deja **5,695 dB** de margen de sample peak.
- `potentialDropouts=[]` y `negativeCorrelations=[]`.

**Límites del análisis.** RMS, picos y bandas usan el mono medio de la parte escrita; clipping incluye también la cola. Correlación y side/mid usan el estéreo activo. `activeTracks` se deriva del MIDI, no de stems de audio. El detector de dropouts solo marca **RMS <−65 dB con ≥2 pistas MIDI activas**: no descarta un hueco menos profundo, la desaparición de un instrumento o un defecto de legato. Las colas de una sección renderizada pueden contener el comienzo de la siguiente; no son una medida aislada del release.

# 2. Jerarquía II, IV y V

## II.A_double_prime supera II.retransition

| Medida | II.retransition, G125–128 / II 69–72 | II.A_double_prime, G129–144 / II 73–88 | Diferencia |
|---|---:|---:|---:|
| RMS de sección | −27,660 dB | **−25,991 dB** | **+1,669 dB** |
| Pico sample | −14,420 dBFS | **−8,587 dBFS** | **+5,833 dB** |
| Semicompás de mayor RMS | −26,348 dB | **−19,356 dB** | **+6,992 dB** |

El clímax **II 81–88 (G137–144)** tiene RMS agregado de **−23,758 dB**, **3,902 dB** por encima de la retransición, y el mismo pico máximo de la sección. La ventaja no depende de un solo golpe: los cuatro compases II 85–88 presentan semicompases desde −27,06 hasta −19,36 dB, frente al rango −29,80 a −26,35 dB de la retransición.

En bandas, II.A_double_prime supera a la retransición en sub80 **+4,67 dB**, 250–2000 Hz **+4,29 dB** y >2 kHz **+5,64 dB**; 80–250 Hz queda prácticamente igual, **−0,33 dB**. Es un aumento de energía y brillo, no un refuerzo indiscriminado del grave.

## IV.climax es el máximo global razonable por las métricas disponibles

- **RMS −24,147 dB** y **pico −5,695 dBFS**: son los máximos de las 36 secciones.
- El semicompás **IV 81, segunda mitad (G297 H2)** alcanza **−16,397 dB RMS** y el pico global.
- IV 77–82 (G293–298) tiene RMS agregado **−22,355 dB**; la llegada IV 81–82 sube a **−19,312 dB**.
- IV.climax también presenta el valor máximo de las cuatro bandas medidas.

**Matiz que no debe ocultarse:** III 45–47, sin el compás de salida, agrega **−21,349 dB**, 1,006 dB por encima de la media de IV 77–82. No invalida el máximo objetivo de IV: su llegada IV 81–82 supera ese tramo de III por **2,037 dB**, su pico es **2,341 dB** mayor y su semicompás máximo supera al de III por **3,119 dB**. Los números describen una crisis III sostenida frente a una llegada IV más dirigida. Que IV se perciba como clímax global y no solo como pico requiere escucha.

## V culmina sin superar la agresividad de IV

| Medida | IV.climax | V.A_double_prime | IV sobre V |
|---|---:|---:|---:|
| RMS de sección completa | **−24,147 dB** | −24,967 dB | **0,820 dB** |
| Pico sample | **−5,695 dBFS** | −6,786 dBFS | **1,091 dB** |
| RMS del clímax escrito | IV 77–82: **−22,355 dB** | V 57–64: −24,038 dB | **1,683 dB** |
| RMS de la llegada | IV 81–82: **−19,312 dB** | V 63–64: −21,993 dB | **2,681 dB** |

V.retransition alcanza un pico de −7,517 dBFS; V.A_double_prime sube a −6,786, pero permanece 1,091 dB por debajo de IV. La culminación de V es más amplia, no más agresiva: V.A_double_prime dura **16 compases / 38,4 s**, frente a **14 / 28,0 s** de IV.climax.

La coda íntima reduce el RMS **7,141 dB** desde el clímax. V.coda_final recupera 3,141 dB, pero su RMS **−28,968 dB** y pico **−14,782 dBFS** quedan, respectivamente, **4,00 dB y 8,00 dB** por debajo de V.A_double_prime. La cola de V.coda_final mide **−47,43 dB**. No hay un crescendo final que contradiga la retirada escrita.

### Bandas de IV frente a V.A_double_prime

| Banda | IV.climax | V.A_double_prime | IV sobre V |
|---|---:|---:|---:|
| <80 Hz | −34,242 dB | −35,401 dB | **1,159 dB** |
| 80–250 Hz | −27,170 dB | −27,814 dB | **0,645 dB** |
| 250–2000 Hz | −28,091 dB | −28,862 dB | **0,771 dB** |
| >2 kHz | −40,739 dB | −43,156 dB | **2,417 dB** |

La mayor separación está en el brillo, compatible con IV más agresivo y V amplio sin Cuivre. La distribución espectral percibida y el dominio de M1 siguen siendo cuestiones de escucha.

# 3. Redoble II 69–72 corregido

- La corrección existe en `generator/lib/support.mjs`, no solo como ajuste manual: para global 125 aplica **velocity 65** y escala CC1 mediante **×0,55**; los demás redobles usan velocity 80.
- En el MIDI, la nota A=57 de II 69–72 tiene **velocity 65**, duración **15,32 qn** y posición absoluta **495,978 qn**, coherente con el inicio nominal 496 y su anticipación.
- CC1 recorre **32→53**, la realización redondeada de la rampa original **58→96 ×0,55**. Los otros **7 redobles largos** conservan velocity 80 y sus rampas originales.
- La nota anticipada reside en un item extendido que empieza en G57, mientras el carril CC aparece en el item G125. La comprobación por posición absoluta confirma que no hay pérdida ni duplicación por ese troceado.
- Los ocho semicompases de II.retransition quedan entre **−29,798 y −26,348 dB RMS**, con 9–10 pistas MIDI activas y sin dropout. El enlace II 72→73 cambia de **−27,141 a −27,008 dB**, solo **+0,133 dB**.

Estas cifras no aíslan el timbal del resto del tutti; su protagonismo percibido y la naturalidad del redoble requieren escucha o un stem.

# 4. Silencios estructurales y enlaces

## Silencios

| Punto | Métricas disponibles | Evaluación |
|---|---|---|
| **I 48, segunda mitad (G48 H2)** | −22,050 dB RMS, −9,972 dBFS de pico, 6 pistas con nota activa | No es silencio absoluto: son sostenidos permitidos. 07 confirma 0 nuevos onsets en el último medio pulso. |
| **II 72, segunda mitad, que contiene la última corchea (G128 H2)** | −27,141 dB RMS, −15,550 dBFS, 9 pistas activas | Continuidad de notas existentes y 0 nuevos onsets en la corchea estructural. La métrica H2 agrega dos negras y no aísla acústicamente la última corchea. |
| **III 48 (G200)** | 0 pistas activas en ambas mitades; RMS **−30,755→−51,585 dB**, picos −13,613→−39,834 dBFS | La energía decae **20,830 dB** entre mitades. Es coherente con cola sin nuevos eventos, no con un dropout; la cualidad del release requiere escucha. |

El único semicompás con `activeTracks=0` en toda la entrega es III 48. No hay otro tramo vacío accidental.

## Enlaces entre movimientos

| Enlace | Último semicompás anterior | Primero del siguiente | Paso RMS | Actividad MIDI |
|---|---:|---:|---:|---:|
| I 56→II 1 (G56→57) | −32,682 dB | −34,408 dB | **−1,726 dB** | 11→8 |
| II 96→III 1 (G152→153) | −31,863 dB | −41,237 dB | **−9,375 dB** | 7→5 |
| III 64→IV 1 (G216→217) | −29,802 dB | −39,365 dB | **−9,563 dB** | 7→5 |
| IV 90→V 1 (G306→307) | −30,802 dB | −38,470 dB | **−7,668 dB** | 9→7 |

No hay un salto a silencio ni una sección sin actividad en los cuatro enlaces. I→II mantiene mejor el nivel; las otras transiciones reducen textura de forma compatible con la entrada íntima escrita. Las cifras por archivos separados no demuestran continuidad de fase, ausencia de clic o naturalidad del relevo: eso exige el archivo completo y escucha.

# 5. Dropouts, correlación, bandas y observaciones locales

## Dropouts y cambios locales

- Por la regla documentada de −65 dB hay **0 eventos**. El semicompás más bajo con actividad MIDI es I 1, primera mitad: **−45,774 dB**, cuatro pistas; no parece un vacío de render.
- Hay **13 descensos locales >6 dB** con igual o mayor número de pistas MIDI activas. Ninguno llega al umbral de dropout ni presenta `activeTracks=0`. Deben escucharse como cambios de textura, especialmente:
  - **III 52→53 (G204 H2→G205 H1): −9,244 dB**.
  - **III 9→10 (G161 H2→G162 H1): −8,038 dB**.
  - **IV 33→34 (G249 H2→G250 H1): −7,796 dB**.
- Las retiradas de sección más grandes también son coherentes con el plan: III.crisis→ausencia **−8,035 dB**, V clímax→coda íntima **−7,141 dB**, IV.climax→liberación **−5,438 dB**.

No hay base objetiva para bloquear por estos descensos. Como `activeTracks` procede del MIDI, solo stems o escucha pueden detectar que una pista concreta ha desaparecido mientras las demás mantienen el RMS.

## Correlación y estéreo

- Correlación mínima/máxima: **0,207** en III.eleccion y **0,783** en III.ausencia; **0 valores negativos**.
- Side/mid queda entre **−8,970 y −1,821 dB**. No hay una indicación de incompatibilidad mono severa.
- Esto no sustituye una escucha mono ni descarta problemas localizados de fase dentro de una sección.

## Bandas

- No hay bandas vacías o no finitas. IV.climax domina los máximos de las cuatro, como corresponde al clímax.
- Tres secciones tienen sub80 por encima de 250–2000 Hz: **III.A_prime (G169–176), +1,069 dB**; **IV.consecuencia (G217–224), +0,804 dB**; **III.A (G153–160), +0,609 dB**. No constituyen clipping ni un error objetivo de entrega, pero su peso y claridad graves deben comprobarse con escucha.
- El mínimo de >2 kHz es III.A, **−60,550 dB**, compatible con una textura muy suave/oscura; no constituye un dropout espectral por sí solo.

# 6. Autorización y límites

## Autorizado

- **Render completo:** sí, como archivo de trabajo.
- **Renders por movimientos:** sí, para revisar continuidad, jerarquía y métricas agregadas.
- No hay clipping, dropout, correlación negativa, banda vacía ni fallo de jerarquía que constituya un bloqueante objetivo con las métricas disponibles.

## No aprobado todavía

- **Máster final o entrega:** no. Los archivos completo/movimientos deben volver a medir clipping, sample/true peak, RMS/LUFS, dropouts, correlación, bandas, duración y colas. El máximo sample de secciones no certifica true peak del máster.
- **Escucha humana:** jerarquía IV frente a III/V, culminación de V por completitud, dominio M1/M2, redoble II 69–72, cuatro enlaces, III 48, descensos locales señalados, grave de III.A_prime, legato, respiración y timbre de sección.
- Las métricas no demuestran individualmente la articulación inicial, la afinación de TIMP o el comportamiento de ReaSynth; cualquier sospecha debe comprobarse en su host/stem sin afirmar que esta revisión la ha superado.

**Decisión: AUTORIZAR MOVIMIENTOS Y MÁSTER DE TRABAJO; NO DECLARAR APROBADO EL MÁSTER FINAL.**