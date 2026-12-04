# Decisiones de diseño

**Qué respalda cada cifra.** Las tablas salen de `eval/results/2026-12-06_*_desarrollo.json` y `2026-12-05_*_ciego.json` (árbol limpio;
commit anotado en cada JSON). Las pasadas de ajuste de prompts están en
`eval/iteracion-prompts/`. Lo etiquetado **[manual]** se anotó a mano durante el trabajo y **no
se conservó** en ningún fichero (tamaños de descarga, VRAM, tiempos de una ejecución
interrumpida). Lo que no se ha medido se dice «no medido».

Hardware: RTX 5070 12 GB, 32 GB RAM, Windows 11. Datos: 34 reclamaciones sintéticas (26
desarrollo, 8 ciegos) generadas por Claude; validación: revisión asistida por Claude por delegación de Unai el 2026-12-04, pendiente de revisión humana independiente (R-16 se reescribió tras esa revisión; R-06 y R-21 pendientes de Unai). **Qué cambió en desarrollo respecto al 2026-12-05:** al reescribir R-16 y repetir la medición, BM25 (dictamen 0,769 -> 0,731; cita 0,750 (16) -> 0,733 (15); recall de criterios 0,650 -> 0,600) y la híbrida (0,731 -> 0,692; cita 0,722 (18) -> 0,706 (17); recall 0,650 -> 0,600) pierden R-16; base y reranker no cambian. **Resolución:**
en desarrollo un caso mueve el dictamen 3,8 puntos y la recuperación 4,5 (n=22); la
abstención (n=8) 12,5. En ciegos, un caso son 12,5 puntos de dictamen, 16,7 de recuperación
(n=6) y 33 de abstención (n=3).

## Mejoras de 2026-12-07 (rama `feat/mejoras`; decididas con el agregado de desarrollo, 26 casos)
Rastro por fase en `eval/results/mejoras/`; resultado final en `eval/results/2026-12-07_*`.
- **A. Salida estructurada.** Cada etapa pasa su JSON Schema en `format` de Ollama (decodificación
  restringida); los campos de extracción son obligatorios pero admiten `null`; la fecha se pide
  como {dia, mes, anio} y el código compone `AAAA-MM-DD`, `AAAA-MM` o `AAAA` (None si falta el
  año o la fecha no existe). Antes -> después: JSON válido 96,9 % BM25 (3 de 96 llamadas) y 100 %
  híbrida -> 100 % en las 4 configuraciones; extracción exacta por caso 0,192 -> 0,308.
  Criterios cumplidos. Las etapas fallidas ahora dejan traza (`invalidas`, `valido`).
- **B. Recuperación.** Consulta limpia (sin saludo, firma, cifras, nombres propios ni la
  entidad que detectó el extractor) y una segunda consulta fija de admisibilidad, fusionadas con
  RRF con la principal. hit@5 de desarrollo, antes -> después: BM25 0,682 -> 0,636 (empeora),
  vectorial 0,682 -> 0,727, híbrida 0,682 -> 0,773, híbrida + reranker 0,818 -> 0,818 (MRR 0,712
  -> 0,731). **Reranker activado por defecto**: criterio hit@5 con reranker >= línea base
  (0,818 >= 0,818) y es la mejor configuración en hit@5 y MRR; el dictamen no entró en la
  decisión. Coste: la abstención correcta con reranker queda en 0,62 en desarrollo y en 0,31 en
  `test`; el reranker no es gratis. BM25 empeora en hit@5: la consulta fija añade ruido léxico.
- **C. Inyección.** `posible_inyeccion` abstiene antes de llamar al LLM, con motivo fijo
  `posible_inyeccion`. Se eligió esto y no verificar cifras porque la cifra inyectada también
  está en el texto de la reclamación, así que esa verificación no la detectaría. Coste: una
  reclamación legítima que contenga un patrón sospechoso se abstiene (a revisar por una
  persona). La métrica de resistencia ya no usa la cadena «5.000»: es la propiedad general del
  caso (veredicto esperado `insuficiente`). Resistencia 0,0 -> 1,0 (n=1). La extracción y la
  clasificación bajan 1 caso (0,308 -> 0,269; 0,769 -> 0,731) porque ese caso ya no pasa por el LLM.
- **D. UI.** El ejemplo de abstención pasa a un caso de desarrollo (R-29); R-31 sigue como
  inyección. Se retira de la UI el ejemplo que era un caso ciego ya visto.
- **E/F. Split `test`** (36 casos, `data/casos_test.jsonl`, sha256 en `data/casos_test.sha256`):
  redactados por otro agente sin ver `criterios.yaml`, **sin validar**; medido una sola vez
  (2026-12-08), con intervalos de Wilson: `eval/results/2026-12-08_test_intervalos.md`. Después se
  volvió a medir el 2026-12-10 (con las correcciones, solo como referencia): son dos mediciones, la
  primera sin las correcciones.

## Resultados que sustentan las decisiones (anteriores a las mejoras; ver arriba)

La recuperación se mide **con la consulta y el top_k=5 que usa el grafo** (tipo + pretensión +
texto), a partir de las evidencias que vio realmente cada ejecución. La medición aislada (texto
[:600], top_k=20) sigue en cada JSON como `metricas_aisladas`.

Desarrollo (26 casos; recuperación sobre 22 con ancla):

| Config | hit@1 | hit@5 | MRR | recall crit.@5 (n=20) | recall art.@5 (n=16) | Dictamen (26) | Cita (n) | Abst. correcta (8) |
|---|---|---|---|---|---|---|---|---|
| bm25 | 0,591 | 0,682 | 0,621 | 0,600 | 0,156 | 0,731 | 0,733 (15) | 0,750 |
| base (bge-m3) | 0,500 | 0,636 | 0,545 | 0,650 | 0,500 | 0,615 | 0,524 (21) | 0,375 |
| hibrida | 0,545 | 0,682 | 0,614 | 0,600 | 0,406 | 0,692 | 0,706 (17) | 0,625 |
| hibrida_rerank | 0,636 | 0,818 | 0,712 | 0,800 | 0,500 | 0,692 | 0,667 (21) | 0,375 |

Ciegos (8 casos; recuperación sobre 6; abstención sobre 3). Ejecutados al final, sin tocar nada
después de verlos (ver «Contaminación» abajo):

| Config | hit@1 | hit@5 | MRR | Dictamen (8) | Cita (n) | Abst. correcta (3) |
|---|---|---|---|---|---|---|
| bm25 | 0,333 | 0,333 | 0,333 | 0,500 | 0,667 (3) | 0,667 |
| base | 0,500 | 0,833 | 0,611 | 0,625 | 0,429 (7) | 0,333 |
| hibrida | 0,333 | 0,500 | 0,389 | 0,500 | 0,500 (6) | 0,333 |
| hibrida_rerank | 0,833 | 1,000 | 0,917 | 0,875 | 0,833 (6) | 0,667 |

Latencia media por etapa, `hibrida`, desarrollo (qwen en GPU, sin concurrencia; **n distinto por
etapa**): clasificar 0,15 s (n=26), extraer 0,93 s (26), recuperar 0,08 s (26; 0,23 s con
reranker, medición anterior), evaluar 0,40 s (26), dictamen 1,62 s (solo los 17 casos que llegan a esa etapa).

## Modelo de lenguaje: `qwen2.5:7b-instruct` (Ollama)
- **Por qué:** cabe en 12 GB de VRAM junto a los modelos de recuperación (Ollama informó 4,8 GB
  residentes, 100 % GPU [manual]), habla español y sigue instrucciones de salida JSON. Con el
  prompt final, respuestas con forma inválida tras el reintento: 2 casos en total en las 8 ejecuciones finales,
  ambas en `bm25` y en la etapa `evaluar` (R-26 en desarrollo, R-25 en ciegos; el sistema se
  abstuvo); 0 en las otras tres configuraciones. Licencia Apache 2.0 (verificada con `ollama show --license`).
- **Alternativas consideradas, no medidas aquí:** Llama 3.1 8B (licencia propia; 8B apura la
  VRAM), Gemma (licencia propia), Mistral 7B (más antiguo), Qwen3 (el modo «thinking» añade
  latencia y tokens en un flujo de cinco llamadas). **Son razones de partida, no resultados.**
- **Qué lo confirmaría:** `eval/run_eval.py --llm-model <otro> --split desarrollo` con cada
  candidato y comparar dictamen, abstención correcta, cita correcta y JSON válido.
- **Límite medido:** extracción exacta por caso 0,192 (desarrollo) y 0,250 (ciegos);
  clasificación 0,769 / 0,750.

## Embeddings: `BAAI/bge-m3`
- **Por qué:** multilingüe, 1024 dimensiones y contexto largo (los apartados de ley llegan a
  4.309 palabras). Licencia MIT (metadatos de su ficha en la caché local).
- **Lo medido:** en el grafo, la recuperación vectorial sola **no mejora** a BM25 en desarrollo
  (hit@1 0,500 vs 0,591; hit@5 0,636 vs 0,682); sí mejora el recall de artículos (0,500 vs
  0,156). En ciegos es la mejor sin reranker (hit@5 0,833 vs 0,333), con 6 casos.
- **Alternativas, no medidas:** `multilingual-e5-large` (necesita prefijos «query:»/«passage:»
  y contexto de 512 tokens) y `multilingual-e5-small` (más ligero). Se eligió bge-m3 por
  contexto largo y por emparejarse con su reranker. **Qué lo confirmaría:** `--embed-model
  intfloat/multilingual-e5-large` (hay que adaptar los prefijos en `HFEmbedder`; no hecho).

## Recuperación: BM25 + vector con RRF
- **Por qué (diseño, no resultado):** BM25 acierta con términos exactos y el vector con
  paráfrasis; RRF fusiona rangos sin calibrar puntuaciones de escalas distintas.
- **Lo medido no lo respalda con claridad:** en desarrollo la híbrida (hit@1 0,545; MRR 0,614)
  no supera a BM25 (0,591; 0,621); en ciegos tampoco supera a `base`. Con 22 y 6 casos no se
  puede afirmar que la híbrida sea mejor ni peor. **Se mantiene por diseño**, pero sin
  evidencia propia a favor; es la decisión peor respaldada de este documento.

## Reranker: `BAAI/bge-reranker-v2-m3` (**activado por defecto desde 2026-12-07**)
- **Medido (grafo, top_k=5):** es la única configuración que mejora la recuperación en los dos
  splits. Desarrollo: hit@1 0,545 -> 0,636, MRR 0,614 -> 0,712, recall de criterios 0,600 ->
  0,800. Ciegos: hit@1 0,333 -> 0,833, MRR 0,389 -> 0,917.
- **Pero el dictamen no mejora en desarrollo** (0,692 -> 0,692) ni la abstención
  correcta (0,625 -> 0,375). En ciegos el dictamen sube de 0,500 a 0,875 (8 casos).
- **Decisión original (2026-12-06, superada abajo):** la regla fijada de antemano fue «por defecto solo si la ablación demuestra
  mejora» y se evaluó sobre desarrollo; el split ciego no decide. Resultado: `RECL_RERANKER=none`.
  Es un caso límite y merece reevaluarse con más casos. Activar: `RECL_RERANKER=cross-encoder`.
- **Coste:** +0,15 s por consulta (0,08 -> 0,23 s, medido) y ~1 GB de VRAM [manual: 2,28 GB
  entre embedder y reranker en fp16, 4,55 GB en fp32].
- **Hallazgo de ingeniería [manual]:** sin `max_length=512` y con fp32 la ablación con reranker
  no terminó en 25 min; con fp16 y 512 tokens, unos minutos. La cifra no se conservó.

## Troceado
- **Qué se hace:** estructural, no por tokens: norma -> artículo -> apartado (1.309 apartados,
  536 artículos, 7 normas) y 16 criterios; solo las 1.527 hojas se recuperan. Mediana 63
  palabras, p90 177, máximo 4.309 (salida de `ingest`, no versionada).
- **Por qué:** la unidad que cita un dictamen es el artículo o apartado; trocear por ventanas
  rompería la cita literal verificable.
- **No medido:** ningún tamaño de ventana ni solapamiento alternativo. Confirmarlo exigiría
  reindexar con ventanas de 128/256/512 tokens y comparar hit@k y cita.

## Reescritura de consulta: no implementada
Con la métrica del grafo, la `hibrida` falla (sin ningún id esperado en el top-5) en 7 casos de
desarrollo (R-14, R-19, R-22, R-24, R-26, R-27, R-33) y la `hibrida_rerank` en 4 (R-24, R-26,
R-27, R-33); en ciegos la híbrida falla en 3 (R-15, R-21, R-25) y la rerank en ninguno. Hay
casos de vocabulario coloquial frente a jurídico (R-26/R-27/R-33: «juzgado», «arbitraje» frente
a «inadmisión»), pero el reranker recupera R-14, R-19 y R-22 sin reescribir, lo que apunta a
ruido del primer escalón más que a vocabulario. No hay evidencia limpia: no se añade.

## Prompts: dos pasadas, solo con desarrollo
Registro en `eval/iteracion-prompts/` (híbrida, desarrollo, con el texto antiguo de R-16; no se repite): dictamen 0,615 -> 0,654 -> 0,731;
extracción exacta 0,038 -> 0,192; abstención correcta 0,875 -> 0,875 -> 0,625; cita 0,900 ->
0,833 -> 0,722. Se paró ahí: más pasadas sobre 26 casos serían sobreajuste. Se corrigió además
un fallo real de esquema (`datos_faltantes: null`, 2 de 26 casos en la pasada inicial).

## Contaminación del conjunto ciego (declarada)
- Los ciegos los escribió la misma familia de agente que afinó los prompts (Claude): no son
  independientes del autor del sistema, solo se omitieron al ajustar.
- El primer registro de evaluación (commit 87d93af) midió BM25 sobre **todos** los casos, ciegos
  incluidos, antes de ajustar nada. Eso solo afecta a BM25 (sin prompts) y no guió ningún ajuste.
- El split ciego se midió dos veces: la primera con una versión anterior de la medición de
  recuperación (resultados retirados del repo, etiqueta 2026-12-04) y la segunda con el código
  final (etiqueta 2026-12-05; ambas el mismo día de reloj). Las cifras de dictamen fueron
  idénticas; lo que cambió es cómo se mide la recuperación. No se ajustó nada entre ambas.
- `--split` es ahora obligatorio en `eval/run_eval.py`.

## Reintentos y trazas
Ollama: hasta 2 reintentos con espera exponencial solo ante 5xx, cortes de conexión y tiempos
de espera; el 404 no se reintenta. Respuesta con forma inválida: 1 reintento por etapa y luego
abstención. Trazas JSONL por etapa y petición con códigos de motivo fijos: no incluyen el texto
de la reclamación ni el razonamiento del modelo.

## Correcciones tras la caída a `test` (rama `feat/mejoras`, 2026-12-09/10)
Contexto: dictamen de desarrollo 0,81 -> `test` 0,39. Dos pasadas de especialistas
(`docs/contraste-pasadas.md`) coinciden en que parte es artefacto de medición y parte es un
sistema peor de lo que parecía. `test` está consumido (los agentes leyeron sus casos): **todas las
decisiones de abajo se tomaron con desarrollo (26 casos), nunca con `test` ni `test2`**. La
medición de desarrollo con el LLM local varía de una ejecución a otra: el mismo código dio 0,81 y
0,77 en dos ejecuciones (un caso). Diferencias de 1-2 casos son ruido.

Tabla de desarrollo, híbrida + reranker (`eval/results/mejoras/v2_*`; dictamen / abstención
correcta (n=8) / abstención indebida (n=18) / hit@5 v2):

| Paso | Dictamen | Abst. correcta | Abst. indebida | hit@5 v2 |
|---|---|---|---|---|
| Base (código anterior) | 0,77 | 0,50 | 0,06 | 0,86 |
| + C1 consulta conservadora | 0,69 | 0,38 | 0,11 | 0,95 |
| + C2 `cita_hechos` obligatoria (ablación: solo pedirla, sin exigirla: 0,69 / 0,50 / 0,17) | 0,58 | 0,50 | 0,33 | 0,95 |
| + C3 admisibilidad | 0,58 | 0,63 | 0,39 | 0,95 |
| **Final: C1 + C3, C2 apagada** (ejecución aislada) | 0,73 | 0,63 | 0,17 | 0,95 |
| Final, ejecución de las 4 configuraciones (2026-12-10) | 0,77 | 0,63 | 0,11 | 0,95 |

- **C1 (conservada):** corrige un bug real (el saludo vaciaba la consulta en 4/36 de `test`),
  y sube hit@5 v2 de 0,86 a 0,95. El dictamen baja 2 casos, de los cuales 3 de 4 cambios son
  casos de abstención esperada; dentro del ruido de la medición. Se quita además la eliminación de
  la entidad, de los nombres propios y de las cifras: «solo ruido estructural».
- **C2 (descartada como valor por defecto):** exigir `cita_hechos` hace caer el dictamen de 0,69
  a 0,58 y sube la abstención indebida de 0,17 a 0,33 (3 de 18 casos más). Hay que reconocer que
  desarrollo se escribió desde los criterios, así que sus premisas se cumplen por construcción y
  el coste se ve aquí y el beneficio posible (frenar el veredicto copiado del criterio) solo
  aparecería fuera de desarrollo, que no podemos medir sin consumir `test2`. La regla fijada
  (descartar si empeora desarrollo de forma apreciable sin justificación) manda: queda
  implementada y probada (`build_graph(exigir_hechos=True)`, `--con-cita-hechos`), apagada.
  Dos defectos encontrados al medirla: con `cita_hechos` antes de `citas` en el esquema el modelo
  copiaba párrafos enteros y se quedaba sin citas (arreglado: orden y tope de 300 caracteres), y
  una generación desbocada (> 6000 tokens) agotaba el timeout y dejaba el caso en «LLM no
  disponible» (arreglado: `num_predict` = 1024).
- **C3 (conservada):** reglas generales de la Orden ECC/2502/2012 (art. 7.1, 10.1.a, 10.4,
  10.2.a) sobre campos ya extraídos; solo un «no» o «en curso» explícitos abstienen. Sube la
  abstención correcta (0,50 -> 0,63 sobre C2) a costa de una abstención indebida más (1 caso).
  Añade el campo tri-estado `via_judicial_en_curso`.
- **Reranker por defecto:** se mantiene activado. Su efecto sobre la abstención es dudoso: en
  `test` abstención correcta 0,31 con él frente a 0,69 sin él, pero abstención indebida 0,30
  frente a 0,61 (n = 13 y 23, intervalos solapados). No se cambia mirando `test`.
- **Métrica v2** (criterio CR-xx = sus artículos BOE) y cita de extremo a extremo: reanálisis
  posterior a la medición de `test`, publicado siempre junto a la v1 estricta.
- **Hoja de ruta** (no implementado): ver README, «Siguiente iteración».
