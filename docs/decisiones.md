# Decisiones de diseño

Regla de este documento: **solo hay cifras medidas aquí** (`eval/results/2026-12-04_*.json`,
árbol limpio, commit anotado en cada JSON). Lo que no se ha medido se dice «no medido».
Hardware: RTX 5070 12 GB, 32 GB RAM, Windows 11. Datos: 34 reclamaciones sintéticas
(26 desarrollo, 8 ciegos), escritas por Claude y aún sin validar por una persona.
Con ese tamaño **un caso mueve 3,8 puntos (desarrollo) o 12,5 (ciegos)**.

## Resultados que sustentan las decisiones

Desarrollo (26 casos; 22 con ancla de recuperación):

| Config | hit@1 | hit@3 | hit@5 | MRR | recall crit.@5 | recall art.@5 | Dictamen | Cita | Abst. correcta |
|---|---|---|---|---|---|---|---|---|---|
| bm25 | 0,545 | 0,591 | 0,636 | 0,601 | 0,650 | 0,125 | 0,769 | 0,750 | 0,750 |
| base (bge-m3) | 0,591 | 0,773 | 0,864 | 0,672 | 0,800 | 0,500 | 0,615 | 0,524 | 0,375 |
| hibrida (BM25+vector, RRF) | 0,636 | 0,818 | 0,818 | 0,712 | 0,800 | 0,375 | 0,731 | 0,722 | 0,625 |
| hibrida_rerank | 0,773 | 0,818 | 0,864 | 0,805 | 0,850 | 0,594 | 0,692 | 0,667 | 0,375 |

Ciegos (8 casos, ejecutados **una sola vez** tras fijar prompts y configuración; no se tocó nada después):

| Config | hit@1 | hit@3 | hit@5 | MRR | Dictamen | Cita | Abst. correcta |
|---|---|---|---|---|---|---|---|
| bm25 | 0,333 | 0,333 | 0,333 | 0,374 | 0,500 | 0,667 | 0,667 |
| base | 0,333 | 0,833 | 1,000 | 0,569 | 0,625 | 0,429 | 0,333 |
| hibrida | 0,500 | 0,667 | 0,667 | 0,595 | 0,500 | 0,500 | 0,333 |
| hibrida_rerank | 0,667 | 1,000 | 1,000 | 0,833 | 0,875 | 0,833 | 0,667 |

Latencia media por etapa, `hibrida`, desarrollo (qwen en GPU, sin concurrencia): clasificar
0,15 s, extraer 0,91 s, recuperar 0,09 s (0,23 s con reranker), evaluar 0,38 s, dictamen 1,57 s.

## Modelo de lenguaje: `qwen2.5:7b-instruct` (Ollama)
- **Por qué:** cabe en 12 GB de VRAM junto a los modelos de recuperación (Ollama informa 4,8 GB
  residentes, 100 % GPU), habla español y sigue instrucciones de salida JSON (con el formato
  `json` de Ollama y reintento, 0 fallos de JSON con el prompt final en las 4 configuraciones
  de desarrollo). Licencia Apache 2.0 en el 7B.
- **Alternativas consideradas, no medidas aquí:** Llama 3.1 8B (licencia propia con
  restricciones y menos español nativo; 8B apura la VRAM), Gemma (tamaños y licencia propia),
  Mistral 7B (más antiguo; español más flojo en las referencias públicas), Qwen3 (más reciente;
  el modo «thinking» añade latencia y tokens que no se querían en un flujo de cinco llamadas).
  **Nada de esto se ha probado con este conjunto**: son razones de partida, no resultados.
- **Qué lo confirmaría:** ejecutar `eval/run_eval.py --llm-model <otro> --split desarrollo`
  con cada candidato y comparar dictamen, abstención correcta, cita correcta y JSON válido.
- **Lo que sí se midió y limita:** extracción exacta por caso 0,192 (desarrollo) y 0,250
  (ciegos); clasificación 0,769 / 0,750. Es la parte más débil del 7B (ver `docs/fallos.md`).

## Embeddings: `BAAI/bge-m3`
- **Por qué:** multilingüe, 1024 dimensiones, buen recuerdo en español y admite textos largos
  (los apartados de ley llegan a 4.309 palabras). En fp16, junto con el reranker, ocupa 2,28 GB de VRAM medidos (4,55 GB en fp32).
- **Lo medido:** frente a BM25 (solo léxico), la recuperación vectorial sube hit@5 de 0,636 a
  0,864 en desarrollo y de 0,333 a 1,000 en ciegos; recall de criterios de 0,650 a 0,800.
- **Alternativas, no medidas:** `multilingual-e5-large` (misma familia de tamaño, necesita
  prefijos «query:»/«passage:», contexto de 512 tokens) y `multilingual-e5-small` (más ligero,
  menos recuerdo esperado). Se eligió bge-m3 por contexto largo y por emparejarse con su
  reranker de la misma familia.
- **Qué lo confirmaría:** `--embed-model intfloat/multilingual-e5-large` en `eval/run_eval.py`
  (hay que ajustar los prefijos en `HFEmbedder`; no está hecho).

## Recuperación: BM25 + vector con RRF
- **Por qué:** BM25 acierta con términos exactos (números de artículo, «comisión») y el vector
  con paráfrasis. RRF fusiona rangos sin calibrar puntuaciones de escalas distintas.
- **Lo medido, y no es un triunfo limpio:** en desarrollo la híbrida mejora a BM25 (hit@1 0,636
  vs 0,545; MRR 0,712 vs 0,601) y a `base` en hit@1/MRR (0,636/0,712 vs 0,591/0,672), pero
  `base` es mejor en hit@5 (0,864 vs 0,818) y en recall de artículos (0,500 vs 0,375). En
  ciegos, `base` supera a la híbrida en hit@3/hit@5 (0,833/1,000 vs 0,667/0,667). Con 8 casos
  no se puede afirmar que la híbrida sea mejor que el vector solo; **se mantiene** por diseño
  (robustez ante términos exactos) y porque en desarrollo gana en hit@1 y MRR.

## Reranker: `BAAI/bge-reranker-v2-m3`, **desactivado por defecto**
- **Medido:** mejora la recuperación en ambos splits (desarrollo: hit@1 0,636 -> 0,773, MRR
  0,712 -> 0,805, recall de artículos 0,375 -> 0,594; ciegos: hit@1 0,500 -> 0,667, MRR 0,595 ->
  0,833). **Pero el dictamen no mejora en desarrollo** (0,731 -> 0,692: un caso) ni la abstención
  correcta (0,625 -> 0,375). En ciegos el dictamen sube a 0,875 (de 0,500), con 8 casos.
- **Decisión:** la regla fijada de antemano fue «solo por defecto si la ablación demuestra
  mejora» y se aplicó sobre desarrollo, que es donde se decide; el split ciego no se usa para
  decidir. Resultado: `RECL_RERANKER=none` por defecto. Es un caso límite: la ganancia de
  recuperación es consistente en los dos splits y merece reevaluarse con más casos. Activar:
  `RECL_RERANKER=cross-encoder`.
- **Coste medido:** +0,14 s por consulta (0,09 -> 0,23 s) (2,28 GB de VRAM medidos entre embedder y reranker en fp16).
  Descubrimiento de ingeniería: sin `max_length=512` el reranker tardaba minutos por consulta.

## Troceado
- **Qué se hace:** estructural, no por tokens: norma -> artículo -> apartado (1.309 apartados,
  536 artículos, 7 normas) y 16 criterios como hojas; solo las 1.527 hojas se recuperan. Mediana
  63 palabras, p90 177, máximo 4.309.
- **Por qué:** la unidad que cita un dictamen es el artículo/apartado; trocear por ventanas de
  tokens rompería la cita literal verificable.
- **No medido:** no se ha probado ningún tamaño de ventana alternativo ni solapamiento.
  Confirmarlo exigiría reindexar con ventanas de 128/256/512 tokens y comparar hit@k y cita.
  Hojas muy largas (hasta 4.309 palabras) son un riesgo conocido para el reranker y el prompt de
  `evaluar` (se recorta a 600 caracteres).

## Reescritura de consulta: no implementada
Revisados los 7 casos de desarrollo sin acierto en top-5 (R-14, R-19, R-22, R-24, R-26, R-27,
R-33). Hay casos de vocabulario coloquial frente a jurídico (R-26/R-27/R-33: «juzgado», «arbitraje»
frente a «inadmisión»), pero también casos con el criterio casi idéntico a otro que sí se recupera
(R-02 frente a R-01), así que no hay evidencia limpia de que la reescritura sea la causa. No se
añade; queda como experimento propuesto.

## Prompts: dos pasadas, solo con desarrollo
Tras la primera medición (dictamen 0,615 en `hibrida`), se cambiaron (1) formatos de extracción
(fecha ISO, importe numérico, `datos_faltantes` nunca null), (2) criterio de relevancia explícito
para los fragmentos `CR-` y (3) cita literal de 8-25 palabras. Dictamen `hibrida` 0,615 -> 0,654
-> 0,731; extracción exacta 0,038 -> 0,192; pero abstención correcta 0,875 -> 0,625. Se paró ahí:
más pasadas sobre 26 casos serían sobreajuste. Los 8 ciegos se midieron una vez, después.
Se corrigió además un fallo real de esquema (`datos_faltantes: null`).

## Reintentos y trazas
Ollama: hasta 2 reintentos con espera exponencial solo ante 5xx, cortes de conexión y tiempos
de espera; el 404 (modelo sin descargar) no se reintenta. JSON inválido del modelo: 1 reintento
por etapa. Trazas JSONL por etapa y petición; no incluyen el texto de la reclamación.
