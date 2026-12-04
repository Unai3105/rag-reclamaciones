# Investigación 2: RAG legal en español con modelos pequeños (qwen2.5-7b, bge-m3, bge-reranker-v2-m3)

Fecha de consulta de todas las fuentes: 2026-12-04. Leyenda: [no verificado] = sin fuente comprobada; [no leído] = la página/PDF no cargó o solo se leyó el resumen. Los PDF de arXiv no se pudieron extraer (flujos comprimidos); de ellos solo se leyó la página de resumen (abs) y se indica.

## 1. Resumen ejecutivo

- No encontré NINGÚN informe público que mida exactamente la combinación qwen2.5-7b + bge-m3 + bge-reranker-v2-m3 en RAG legal o de reclamaciones en español. Lo más cercano: bge-m3 en MIRACL-es (nDCG@10 56,1 denso; 59,7 con los tres modos) [3], un TFG sobre BOE (no accesible, 403) [no leído] [9] y fine-tunes de bge-m3 en tarjetas de HF sin base ni conjunto de evaluación documentados [14]. Cualquier cifra "de otros equipos" para esta pila exacta es [no verificado].
- La caída dev→test (dictamen 0,81→0,39; hit@5 0,82→0,48) es el patrón típico de ajustar y medir en el mismo conjunto pequeño; la literatura confirma que el cuello de botella es la recuperación (Legal RAG Bench: "la recuperación fija el techo"; el cambio de embedder movió la precisión de recuperación 34 puntos frente a efectos moderados al cambiar de LLM) [5], en inglés/australiano y con modelos grandes.
- En modelos <=7B, el problema añadido es el uso del contexto: con recuperación perfecta (oracle) fallan en extraer la respuesta entre 85 % y 100 % de las veces en preguntas que no sabían sin contexto, y el contexto destruye entre 42 % y 100 % de respuestas antes correctas [11] (inglés, QA general, modelos de 360M a 8B incluido Qwen2.5; extrapolar a 7B jurídico en español con cautela).
- Mejor evidencia positiva: troceado respetando la estructura (ya lo haces) [6][7]; contextualización de chunks, -35 % a -67 % de fallos top-20 en dominios no jurídicos [4]; umbrales basados en distribución de scores (score gap) mejor que magnitud cruda [12].
- Evidencia negativa/contradictoria: rerankers genéricos empeoraron en LegalBench-RAG [2]; añadir query rewriting + reranking REDUJO la abstención correcta en un benchmark de abstención [13]; la decodificación restringida puede dañar el razonamiento (disputado) [10].
- Techo realista con 7B + estas piezas: el dictamen correcto en consultas coloquiales reales probablemente quedará por debajo de lo medido en dev; una cifra en torno a la del test actual con mejoras modestas es plausible, pero no hay cifra publicada comparable [no verificado]. Mejor no prometer más de la mejora medida en un conjunto nuevo.
- Recomendación (detalle en sección 7): (1) crear un conjunto nuevo, congelado, de consultas coloquiales y medir por separado recuperación y dictamen; (2) contextualización de chunks (prefijo con norma/título/rúbrica) y reescritura de la consulta a lenguaje normativo solo si mejora en el conjunto nuevo; (3) abstención con señales de distribución (gap entre top-1 y top-k) en lugar de un umbral absoluto, calibrada en un conjunto distinto del de evaluación; (4) verificación determinista de citas post-generación en lugar de confiar en el modelo.

## 2. Consultas realizadas (WebSearch)

1. LegalBench-RAG benchmark retrieval results chunking
2. BGE M3-Embedding multilingual dense sparse multi-vector MIRACL results
3. RAG legal español evaluación BOE recuperación embeddings arXiv
4. Anthropic contextual retrieval reduction retrieval failures reranking
5. HyDE hypothetical document embeddings query rewriting small LLM RAG negative results
6. Qwen2.5-7B-Instruct RAG faithfulness citation small LLM versus 14B evaluation multilingual
7. Spanish legal benchmark LLM retrieval dataset consumer law Spanish embeddings evaluation bge-m3
8. RAG abstention calibrated threshold reranker score unanswerable noisy queries typos robustness retrieval
9. few-shot prompting RAG small models lost in the middle distractor documents accuracy drop
10. constrained decoding JSON schema reasoning accuracy degradation "Let Me Speak Freely"

Más 18 lecturas con WebFetch (resúmenes, HTML y model cards). No cubierto por falta de tiempo: MultiLegalPile, benchmarks españoles de consumo, 14B cuantizado frente a 7B en RAG (búsqueda sin resultado directo), typos/ruido coloquial en retrievers (sin resultado específico).

## 3. Hallazgos por técnica (fichas)

Convención de evidencia: [ES-jur] español jurídico; [EN-jur] inglés/otro jurídico; [otro] otro dominio.

### 3.1 Troceado por artículo/apartado frente a ventanas fijas
- Qué es: respetar la estructura del texto legal en lugar de cortar cada N caracteres.
- Evidencia: StrucChunk (BM25 + BGE-M3 con RRF, estructura de provisiones): Char-Recall@8 48,18 % frente a 23,59 % del mejor baseline en LegalBench-RAG (6.858 pares); el troceado explica 73-88 % de la ganancia en otros corpus; HR@5 0,856 vs 0,594 en NitiBench (tailandés) [6] (solo resumen leído; texto completo [no leído]; preprint, sin revisión, autoría pequeña). En el LegalBench-RAG original, recursive splitter vs. naive 500 caracteres: R@8 26,30 vs 21,30 pero a R@64 el naive recuperaba más (76,39 vs 62,22), y por dataset los resultados se cruzan [2]. [EN-jur] + una lengua afín no romance.
- Condiciones: documentos jerárquicos. Ya implementado en el proyecto; la ganancia futura es poca.
- Coste: ya hecho. Riesgo: bajo.

### 3.2 Contextualización de chunks (contextual retrieval / resumen por documento)
- Evidencia: fallos top-20: 5,7 % → 3,7 % (contextual embeddings), 2,9 % (+ BM25 contextual), 1,9 % (+ reranker Cohere) con embeddings Gemini; datasets de código, ficción, arXiv, ciencia; coste 1,02 $/M tokens de documento con LLM de nube; resúmenes genéricos aportaron poco según Anthropic [4] [otro]. En jurídico: Summary-Augmented Chunking (prefijo de resumen del documento) reduce el desajuste a nivel documento y mejora precisión/recall; un resumen genérico superó a uno guiado por expertos (sin cifras en el resumen; texto completo [no leído]) [8] [EN-jur].
- Condiciones: útil cuando muchos documentos se parecen (normas similares). Aquí el equivalente barato es anteponer norma + título + rúbrica del artículo (sin LLM), lo que ya cubre parte del efecto [no verificado para este caso].
- Coste: 2-6 h (prefijo determinista) o más si se usa LLM local para generar contexto (re-indexar, sin VRAM extra con el mismo qwen). Riesgo: bajo-medio; puede diluir el chunk.

### 3.3 Query rewriting / descomposición / HyDE
- Evidencia: Rewrite-Retrieve-Read mejora consistentemente QA abierta con un reescritor pequeño entrenado por RL, sin cifras en el resumen [15] [otro, inglés]. HyDE supera a Contriever no supervisado; probado en sw, ko, ja; con InstructGPT [16] [otro]. Un informe pequeño con modelos Gemma 1B/4B: HyDE añadió 25-40 % de latencia y alucinaciones en recuperación de datos personales [17 en bibliografía; solo resumen de búsqueda, no abierto] [no leído]. DeclineCraft: reescritura + reranking bajan la abstención correcta (54,7 % → 49,8 % de media en hibrido→ambos, según un resumen de búsqueda; el resumen abierto solo confirma que baja en los 12 modelos) [13].
- Condiciones: consultas coloquiales y ruidosas sí encajan con la hipótesis de HyDE/reescritura, pero con 7B la generación puede introducir errores. No hay evidencia en español jurídico.
- Coste: 4-8 h; una llamada LLM extra por consulta. Riesgo: medio (puede reducir abstención correcta, recortar recall si el modelo fija una sola lectura).

### 3.4 Umbrales del reranker y abstención calibrada
- Evidencia: bge-reranker-v2-m3 da puntuaciones sin acotar; con `normalize=True` pasan por sigmoide; la model card no recomienda ningún umbral [1]. Umbrales de magnitud cruda pierden poder discriminante cuando la consulta exige más que similitud semántica; Score Gap (s1 - sk) mejora el AUROC de abstención hasta 0,16 (BEIR/BRIGHT/TEMPO, otro dominio, sin 7B) [12]. Existe una propuesta de abstención por reranker con código abierto [18] (sin cifras leídas).
- Condiciones: calibrar con un conjunto distinto del de evaluación. No ajustar sobre el split test ya medido.
- Coste: 3-6 h, sin VRAM extra. Riesgo: medio (sobreajuste al conjunto de calibración).

### 3.5 Few-shot en el prompt de dictamen
- Evidencia: no encontré estudio directo en RAG con modelos pequeños [no verificado]. Contexto adverso: distractores y posición influyen (lost in the middle, U-shaped) [19]; reordenar pasajes según preferencias del LLM no superó a barajar al azar según un resumen de búsqueda [no leído].
- Coste: 2-4 h. Riesgo: medio (más tokens, el modelo copia los ejemplos; los ejemplos deben ser generales y no del conjunto de evaluación).

### 3.6 Salida estructurada y verificación de citas
- Evidencia: Ollama admite `format` con JSON schema, recomienda temperatura 0 y validar con Pydantic [20]. Tam et al. 2024: las restricciones de formato dañan el razonamiento y la más estricta (JSON-mode) fue la peor en las tareas de razonamiento; mitigación: responder en lenguaje natural y luego formatear [10] (resumen de búsqueda, texto [no leído]). Trabajos posteriores discuten que el daño viene del prompt y no del decodificador y otro 2026 afirma que la decodificación restringida supera a la libre con prompts igualados [10b, resumen de búsqueda, no leído].
- Para citas: lo robusto es verificar de forma determinista que cada cita (norma, artículo, apartado) existe y que el texto citado aparece en un pasaje recuperado; no depende del modelo [no verificado como mejora medida; es práctica estándar].
- Coste: 3-6 h. Riesgo: bajo (verificación), medio (restricción de formato).

### 3.7 Modelos 14B cuantizados frente a 7B
- Evidencia: no encontré comparación directa 7B vs 14B en RAG con citas en español [no verificado]. Qwen2.5 (informe técnico) solo da claims del 72B en el resumen [21]. Un estudio con modelos hasta 8B muestra el límite de uso del contexto [11]. DeclineCraft: más parámetros dan más exactitud (rho 0,60) pero no más abstención correcta [13] (27 LLM, no nombrados en el resumen).
- Condiciones: 12 GB permiten ~14B en Q4/Q5 con contexto corto; el coste es latencia.
- Coste: 2-4 h para probar con Ollama; requiere descargar el modelo (necesita permiso). Riesgo: bajo, pero el beneficio en abstención es dudoso.

### 3.8 Self-consistency / votación
- Evidencia: mejoras de +17,9 % en GSM8K sobre cadena de pensamiento, +6,4 % en StrategyQA [22] (razonamiento aritmético/sentido común, otro dominio). No hay evidencia en dictamen jurídico. Con temperatura 0 hace falta muestrear.
- Coste: 2-3 h; multiplica la latencia por N. Riesgo: medio. Útil sobre todo para estimar confianza (desacuerdo → abstención) [no verificado].

### 3.9 bge-m3: sparse y multi-vector
- Evidencia: MIRACL nDCG@10 medio: denso 69,2; sparse 53,9; multi-vector 70,5; denso+sparse 70,4; los tres 71,5. En español: 56,1 / 38,6 / 57,8 / 58,1 / 59,7 [3] [es, dominio general, Wikipedia]. En documentos largos (MLDR) el sparse es fuerte (62,2) y denso+sparse llega a 64,8. Es decir, la mezcla da +3,6 puntos en español sobre denso solo, un techo modesto.
- Condiciones: tu BM25 + denso con RRF ya cubre lo principal; multi-vector (ColBERT) requeriría índice propio.
- Coste: 6-12 h para multi-vector (dependencia FlagEmbedding, más almacenamiento). Riesgo: medio.

### 3.10 Defensas ante prompt injection en documentos recuperados
- Evidencia: PoisonedRAG: 90 % de éxito inyectando 5 textos maliciosos; las defensas probadas fueron insuficientes [23] [otro, inglés]. En este proyecto el corpus es el BOE (cerrado y de confianza), el riesgo principal está en la consulta del usuario, no en el corpus.
- Medidas generales baratas: delimitar el contexto como datos, no ejecutar instrucciones del contexto, salida validada por esquema. Efectividad [no verificado].
- Coste: 1-2 h. Riesgo: bajo.

## 4. Resultados de referencia (qwen2.5-7b / bge-m3 / bge-reranker-v2-m3)

| Fuente | Tarea | Métrica | Valor | Idioma | Pila |
|---|---|---|---|---|---|
| [3] M3 paper | MIRACL dev, recuperación | nDCG@10 | es: denso 56,1; todo 59,7 | español (general) | solo bge-m3 |
| [3] | MLDR test | nDCG@10 | denso 52,5; todo 65,0 | 13 idiomas | solo bge-m3 |
| [6] StrucChunk | LegalBench-RAG | Char-Recall@8 | 48,18 % (BM25+bge-m3+RRF, troceado estructural) | inglés | bge-m3, sin LLM |
| [6] | NitiBench-CCL | HR@5 | 0,856 | tailandés | bge-m3 |
| [14] tarjeta HF (fine-tune bge-m3) | recuperación jurídica española | nDCG@10 | 0,738 (acc@1 0,55) | español | bge-m3 afinado; conjunto de eval no documentado |
| [11] | RAG con oracle | tasa de fallo de extracción | 85-100 % en preguntas sin contexto resolubles | inglés | Qwen2.5 hasta 8B, entre otros |
| [1] reranker card | reranker | cifras solo en imágenes | [no leído] | multilingüe | bge-reranker-v2-m3 |

No existe en lo que encontré ninguna fila con qwen2.5-7b + bge-m3 + bge-reranker-v2-m3 juntos en dominio jurídico en español.

## 5. Lo que no funciona o es dudoso

- Reranker genérico en jurídico: en LegalBench-RAG el reranker de Cohere (inglés) fue peor que sin reranker [2]; otro trabajo afirma que el reranking posterior es peor que el troceado estructural (leído solo en un resumen de búsqueda) [6]. No es evidencia sobre bge-reranker-v2-m3, que no se probó ahí.
- Query rewriting + reranking pueden bajar la abstención correcta [13].
- Umbrales absolutos de score: poco fiables [12].
- Anomalías en [2]: la fila "Naive + Cohere" coincide con la de RCTS sin reranker (posible error de copia); el recall del naive a k=64 supera al de RCTS. Confianza reducida.
- Restricción de formato: resultados contradictorios [10].
- Contexto en modelos pequeños: añadir contexto puede perjudicar [11]; también "lost in the middle" [19].
- Alucinación de HyDE con modelos pequeños (informe único) [no leído].
- Un artículo crítico (Medium) sostiene que se puede lograr la ganancia de contextual retrieval sin implementarla; no verificado [no leído].

## 6. Techo realista frente a mejora barata

Sesgos de la literatura que afectan a la confianza: benchmarks pequeños (100 preguntas en Legal RAG Bench [5]; 121 preguntas en el TFG [9]); posible contaminación con modelos de nube; fine-tunes evaluados en conjuntos internos sin baseline [14]; preprints sin revisión (varios de 2026 [6][11][12][13]); métricas distintas no comparables (carácter vs. pasaje, recall@k vs. hit@k); medir y ajustar en el mismo split (el síntoma del proyecto). Todo ello baja la confianza en cifras absolutas; las direcciones (recuperación manda, magnitud cruda falla) son más fiables que los números.

Techo (con justificación):
- Recuperación: bge-m3 en español general tiene nDCG@10 de 56-60 en MIRACL [3]; en consultas coloquiales contra normas la brecha vocabulario/estructura limita el techo; no se superará sin afinar el embedder o sin enriquecer el índice [inferencia, no verificado].
- Generación: un 7B no usa fiablemente el contexto [11]; las citas literales y la abstención son la parte más débil. Cabe esperar un techo claramente inferior al 0,81 de dev; el nivel alcanzable en consultas reales es [no verificado] y debe medirse.

Mejora barata (sin cambiar de modelo): contextualización determinista del chunk, verificación de citas, abstención por señales de distribución, medición correcta con split nuevo.

## 7. Mejoras recomendadas (ordenadas por mejora esperada/esfuerzo)

Requisito previo común: un conjunto NUEVO, congelado antes de tocar nada, con redacciones coloquiales reales; dividirlo en calibración y evaluación; no usar el split test ya medido para ajustar ni calibrar; informar intervalos de confianza (con n pequeño, ±10 puntos son normales).

1. Verificación determinista de citas + salida validada (3-6 h, riesgo bajo). Mejora esperada: las citas pasan de casi nulas a válidas por construcción cuando existan; efecto en dictamen indirecto. Incertidumbre: media; la verificación no corrige el razonamiento. Medición: porcentaje de citas existentes y de citas que sustentan la conclusión, en el conjunto nuevo.
2. Contextualización de chunks (prefijo norma/título/rúbrica) (2-6 h, riesgo bajo-medio). Mejora esperada en hit@5: de unos pocos puntos a, en el mejor caso, una tercera parte de fallos menos (según [4], otro dominio, 35-67 % de reducción de fallos con otras condiciones); en tu caso rango plausible +2 a +10 puntos de hit@5 [estimación mía, no verificado]. Medición: hit@5 y recall@k en el conjunto nuevo contra la línea base.
3. Abstención con score gap y varias señales (3-6 h, riesgo medio). Mejora esperada: abstención correcta de 0,31 hacia algo mejor; AUROC hasta +0,16 en [12] (otro dominio); rango para ti +0,03 a +0,15 [estimación, no verificado]. Medición: abstención correcta y falsos rechazos, con calibración en un conjunto y evaluación en otro.
4. Reescritura de la consulta a lenguaje normativo (4-8 h, riesgo medio). Mejora incierta (de negativa a +10 puntos de hit@5 [estimación]); adoptar solo si mejora la recuperación sin bajar la abstención correcta [13]. Medición: ambas métricas a la vez.

No priorizadas: 14B (necesita descarga y permiso; beneficio dudoso en abstención), self-consistency (coste de latencia), multi-vector (esfuerzo alto, +1-2 puntos en MIRACL-es).

## 8. Bibliografía (consulta: 2026-12-04)

Primarias marcadas con (P).
1. (P) bge-reranker-v2-m3, model card: https://huggingface.co/BAAI/bge-reranker-v2-m3 (resultados solo en imágenes)
2. (P) LegalBench-RAG, Pipitone y Alami: https://arxiv.org/html/2408.10343v1 (resumen: https://arxiv.org/abs/2408.10343)
3. (P) BGE M3-Embedding: https://arxiv.org/html/2402.03216v4 (las cifras las extrajo la herramienta de lectura; la model card indica una corrección de resultados MIRACL en 2024-07-01, https://huggingface.co/BAAI/bge-m3, vista en resultados de búsqueda; v4 puede ya incluirla [no verificado])
4. (P) Anthropic, Contextual Retrieval: https://www.anthropic.com/engineering/contextual-retrieval
5. (P) Legal RAG Bench: https://arxiv.org/abs/2603.01710 (solo resumen)
6. (P) StrucChunk: https://arxiv.org/abs/2610.26313 (solo resumen; PDF [no leído])
7. LegalBench-RAG vs. troceado (ver 2 y 6)
8. (P) Towards Reliable Retrieval in RAG Systems for Large Legal Datasets: https://arxiv.org/abs/2510.06999 (solo resumen)
9. TFG RAG sobre BOE (URJC): https://burjcdigital.urjc.es/server/api/core/bitstreams/e6ebfb06-97f4-4154-83f4-c734349bd211/content [no leído, 403; datos 121 preguntas/567 juicios solo del resumen de búsqueda]
10. (P) Tam et al., Let Me Speak Freely?: https://arxiv.org/html/2408.02442v3 (solo resumen de búsqueda [no leído]); 10b: https://arxiv.org/pdf/2610.35328 [no leído]
11. (P) Small models and retrieved context: https://arxiv.org/abs/2603.11513
12. (P) The Magnitude Mirage: https://arxiv.org/abs/2609.15578
13. (P) DeclineCraft: https://arxiv.org/abs/2610.28340
14. Fine-tune bge-m3 jurídico español (tarjeta HF): https://huggingface.co/dariolopez/bge-m3-es-legal-tmp-6
15. Rewrite-Retrieve-Read: https://arxiv.org/abs/2305.14283
16. HyDE: https://arxiv.org/abs/2212.10496
17. Informe HyDE con Gemma pequeños: https://arxiv.org/abs/2506.21568 [no leído]
18. Towards Trustworthy Reranking: https://arxiv.org/abs/2402.12997 (solo resumen)
19. Lost in the Middle: https://arxiv.org/abs/2307.03172
20. Ollama, structured outputs: https://ollama.com/blog/structured-outputs
21. Qwen2.5 Technical Report: https://arxiv.org/abs/2412.15115 (solo resumen)
22. Self-consistency: https://arxiv.org/abs/2203.11171
23. PoisonedRAG: https://arxiv.org/abs/2402.07867
