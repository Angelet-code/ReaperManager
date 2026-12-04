# EL ATLAS DE LA ÚLTIMA LUZ
## 09 — Veredicto de entrega

**LISTO COMO PROYECTO + MÁSTER TÉCNICA, PENDIENTE DE APROBACIÓN HUMANA.** No se ha encontrado un error objetivo de estructura, duración, formato o clipping que obligue a corregir o repetir los archivos antes de presentarlos. La aprobación artística y la validación sonora final siguen pendientes.

**Alcance.** Se leyeron `qa/master-metrics.json`, `qa/section-metrics.json`, `qa/master-per-second.json`, `Resumen - El Atlas de la Ultima Luz.md`, `out/validation.json` y el RPP guardado. Se comprobaron existencia, estructura y coherencia numérica de los archivos. No se ejecutó REAPER y **no se afirma escucha**.

# 1. Archivos, proyecto y estructura

- Existen y contienen datos los **43/43 archivos comprobados**: proyecto RPP, máster, 5 movimientos y 36 secciones.
- `El Atlas de la Ultima Luz.rpp` tiene estructura completa, **27 pistas en el mismo orden que `build.json`**, **21 instrumentos + 6 buses** y **36 marcadores** de sección.
- Los seis buses —WOODWINDS, BRASS, PERCUSSION, COLOUR, STRINGS y SUPPORT— contienen **0 items y 0 plugins** en el RPP.
- `out/validation.json` conserva `PASS_STATIC`, **78/78 checks**, `errors=[]`, **1.496/1.496 notas fuente cubiertas** y `bridge.unresolved=[]`.
- `soundQualityValidated=false` es coherente con el estado real: no convierte la entrega en una aprobación artística.

# 2. Duración, formatos y movimientos

## Máster completo

- Escrito: **898,545455 s = 14:58,545**; `validation` lo redondea a 14:58,5 sin contradicción.
- Archivo: **903,545 s = 15:03,545**.
- Diferencia: **4,999545 s**, coherente con los 5 s de cola declarados, sin añadir compases.
- Formato: **WAV estéreo, 24 bits, 48 kHz**.

## Movimientos

| Movimiento | Escrito | Archivo | Cola incluida | RMS | Pico | Correlación |
|---|---:|---:|---:|---:|---:|---:|
| I | 160,000 s | 161,500 s | 1,500 s | −30,371 dB | −9,060 dBFS | 0,451 |
| II | 174,545455 s | 176,045 s | 1,499545 s | −28,492 dB | −6,036 dBFS | 0,381 |
| III | 192,000 s | 193,500 s | 1,500 s | −28,799 dB | −5,599 dBFS | 0,420 |
| IV | 180,000 s | 181,500 s | 1,500 s | −27,306 dB | **−3,253 dBFS** | 0,411 |
| V | 192,000 s | 197,000 s | 5,000 s | **−27,199 dB** | −5,553 dBFS | 0,402 |

Los cinco son **WAV estéreo, 24 bits, 48 kHz** y tienen **0 muestras clipeadas**. La suma de sus archivos es 909,545 s porque cada movimiento incluye su propia cola; no debe compararse con la duración del máster como si fueran tramos concatenados sin solapes.

V supera a IV por solo **0,107 dB de RMS de movimiento completo**, mientras IV conserva el pico más alto, **2,300 dB** por encima de V. Junto con las métricas de secciones de 08, esto es compatible con IV como clímax de agresividad y V como culminación amplia. La percepción de esa jerarquía sigue requiriendo escucha.

# 3. Clipping, nivel y correlación del máster

| Métrica | Resultado |
|---|---:|
| RMS | **−28,219 dB** |
| Pico de muestra | **−2,680 dBFS** |
| Margen hasta 0 dBFS | **2,680 dB** |
| Muestras con \|sample\| ≥0,999 | **0** |
| Correlación estéreo | **0,415** |

No hay clipping de muestra ni indicación de inversión de fase global. Las secciones tampoco presentan clipping, dropouts por la regla documentada ni correlaciones negativas.

**Comparabilidad.** `analyze_master.py` calcula RMS entre ambos canales y pico sobre cualquier canal; `analyze_sections.py` usa el mono medio para RMS y pico. Por ello el pico del máster, −2,680 dBFS, no debe compararse directamente con el máximo mono de secciones, −5,695 dBFS, como si fueran la misma magnitud.

**Comprobación adicional de identidad.** IV.climax no es sample-idéntico entre su WAV de sección y el mismo intervalo del máster: tras la mejor alineación, la correlación mono es **0,754**, con picos mono **−5,695 frente a −5,201 dBFS**. No se ha determinado la causa y no hay por qué atribuirla a una mezcla incorrecta. Si las secciones son QA local, esto no bloquea la entrega; si se presentaran como cortes bit a bit del máster, esa equivalencia sería incorrecta. La aprobación debe apoyarse en las métricas del máster real, no suponer que las secciones lo sustituyen.

# 4. Enlaces, silencios y cola final

## Enlaces

Las métricas de secciones y la serie por segundo del máster no muestran un vacío en los cuatro enlaces. Los cambios de RMS entre los semicompases limítrofes ya medidos son:

| Enlace | Paso RMS | Interpretación permitida |
|---|---:|---|
| I 56→II 1 | −1,726 dB | Continuidad sin salto a silencio. |
| II 96→III 1 | −9,375 dB | Retirada fuerte, compatible con la entrada íntima de III. |
| III 64→IV 1 | −9,563 dB | Retirada fuerte, compatible con IV.consecuencia. |
| IV 90→V 1 | −7,668 dB | Reducción compatible con V.intro. |

En el máster, los segundos que rodean los límites mantienen valores finitos y no vacíos; no aparece un segundo de silencio digital en esos puntos. La resolución disponible no certifica ausencia de clic, continuidad de fase ni naturalidad del relevo: eso exige escucha en el archivo completo.

## Silencios estructurales

- **I 48:** la ventana de último medio pulso queda documentada, pero sus valores por segundo −21,542/−29,067 dB no aíslan ese medio pulso. La ausencia de nuevos onsets procede de la validación MIDI; el sostenido audible no es un error.
- **II 72:** −26,407 dB corresponde al segundo que contiene la última corchea, no a una medición independiente de esa corchea.
- **III 48:** la sección medida por medias barras decae **−30,755→−51,585 dB** con 0 pistas MIDI activas. En la serie del máster aparecen −37,561/−49,944/−35,853 dB a resolución de un segundo; el tercer valor ya comparte tiempo con III 49 y no debe interpretarse como un nuevo ataque dentro de la cola.
- Las notas de `master-metrics.json` lo declaran correctamente: **las ventanas de un segundo no certifican cortes breves**.

## Cola natural final

La cola empieza en **898,545455 s** y termina en **903,545 s**. Después del último segundo con contenido escrito, el RMS por segundo evoluciona:

**899 s: −56,215 dB → 900: −63,177 → 901: −68,428 → 902: −75,663 → 903: −83,286 dB**. El pico del último segundo parcial es **−74,709 dBFS**.

Es una disminución continua compatible con la cola prevista, sin nivel terminal elevado. No equivale a afirmar que la escucha del decaimiento sea ideal.

# 5. Revisión del Resumen y honestidad de limitaciones

El Resumen coincide con los datos en duración, formato, cinco movimientos, 21 instrumentos + 6 buses, 78 checks, 48 pruebas, 59 cortes, 36 secciones, corrección del redoble II 69–72 y cifras principales del máster.

Son especialmente honestas y deben conservarse las declaraciones de que:

1. Falta aprobación mediante **escucha humana**; memorabilidad, naturalidad, emotividad y equilibrio no se derivan de estas métricas.
2. VC de sección y HN a6 no son solistas reales; la digitación de guitarra no ha sido validada por un guitarrista.
3. No existe una calibración exhaustiva nueva de cada patch ni confirmación visual independiente de la articulación iluminada en Kontakt.
4. Segundas graves, microcruces legato, síntesis y jerarquía M1/M2 requieren escucha.
5. RMS y pico de muestra **no son LUFS ni true peak**.

**Precisiones editoriales, no bloqueantes de audio:**

- Al incorporar este informe a la entrega documental, la referencia del Resumen «00-direccion.md a 08-revision-secciones.md» debe ampliarse a **09-veredicto-entrega.md**.
- La advertencia estática de `validation.json` que marca TIMP como provisional representa el estado del build, mientras el Resumen documenta pruebas posteriores mediante renders. No deben presentarse como dos estados actuales contradictorios. Las frecuencias D=50≈74 Hz, A=57=110 Hz y G=55≈99 Hz no se recalculan desde los JSON de máster/secciones; esta revisión no las certifica de forma independiente.

# 6. Veredicto final

- **Proyecto RPP:** listo como archivo de trabajo completo y estructuralmente coherente.
- **Máster WAV:** técnicamente completo en duración, formato, ausencia de clipping de muestra y cola; pendiente de aprobación humana.
- **Movimientos y secciones:** presentes y útiles para revisión; no asumir identidad bit a bit con el máster.
- **Errores objetivos que exijan repetir render antes de responder:** **ninguno detectado**.
- **Antes de una aprobación final:** escucha humana del máster real, revisión de enlaces/silencios y, si se exige una entrega con especificaciones de loudness, medición adicional de **true peak y LUFS**.

**ENTREGA AUTORIZADA COMO PROYECTO + MÁSTER TÉCNICA PENDIENTE DE APROBACIÓN HUMANA.**