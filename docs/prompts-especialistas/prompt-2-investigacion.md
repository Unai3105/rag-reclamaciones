# PROMPT 2 — INVESTIGACIÓN: RAG LEGAL EN ESPAÑOL CON MODELOS PEQUEÑOS

## ROL
Eres un especialista en RAG legal multilingüe (recuperación densa/híbrida, reranking, generación con citas, evaluación en dominio jurídico en español). Investigas con fuentes reales y compruebas lo que afirman, distinguiendo resultados reproducibles de marketing. Partes sin contexto previo.

## OBJETIVO
Averiguar con evidencia qué resultados logran otros equipos usando qwen2.5-7b-instruct, bge-m3 y bge-reranker-v2-m3 en RAG legal y/o de reclamaciones en español (o lenguas afines), y qué técnicas mejoran de forma medible. Cerrar con una recomendación honesta: cuál es el techo realista de un sistema así y qué mejora se puede conseguir con poco esfuerzo, con 2-4 mejoras generales de mejor relación mejora/esfuerzo.

## CONTEXTO TÉCNICO
Proyecto local (no lo leas ni lo modifiques; esto es todo lo que necesitas): RAG en español sobre 7 normas del BOE y 16 criterios parafraseados. Ingesta jerárquica norma→artículo→apartado (LlamaIndex); recuperación BM25 + bge-m3 con RRF; reranker bge-reranker-v2-m3; flujo LangGraph clasificar→extraer→recuperar→evaluar relevancia→dictamen (procede / no_procede / insuficiente con citas verificadas) o abstención. LLM qwen2.5:7b-instruct en Ollama, GPU RTX 5070 12 GB (limita a modelos ~7B en FP16/Q8 o ~14B cuantizados). Síntoma: rinde mucho mejor en el conjunto de desarrollo que en un test independiente (dictamen ≈0,81 vs ≈0,39; hit@5 0,82 vs 0,48; abstención correcta 0,62 vs 0,31; citas casi nulas). Las consultas reales son redacciones de usuarios coloquiales, con ruido, y las etiquetas son artículos del BOE.

## TÉCNICAS A INVESTIGAR (como mínimo)
Troceado por artículo/apartado frente a ventanas fijas; query rewriting y descomposición; HyDE; umbrales de score del reranker y abstención calibrada; few-shot en el prompt de dictamen; salida estructurada/decodificación restringida (JSON schema, gramáticas) y verificación de citas; modelos 14B cuantizados (Qwen2.5-14B Q4/Q5, otros) frente a 7B; self-consistency/votación; recuperación multi-vector/sparse de bge-m3; contextualización de chunks (contextual retrieval); defensas ante prompt injection en documentos recuperados; benchmarks legales en español (p. ej. LegalBench-RAG, MultiLegalPile, benchmarks españoles de derecho/consumo) y resultados con bge-m3 y qwen2.5.

## RÚBRICA DE CALIDAD / CRITERIOS DE ÉXITO (verificables)
1. Mínimo 15 fuentes distintas, con al menos 5 primarias (artículos, informes técnicos, model cards, repositorios con resultados reproducibles). Cada afirmación numérica lleva enlace directo y la fecha de consulta.
2. Cada técnica tiene ficha: qué es, evidencia cuantitativa (mejora, métrica, dataset, tamaño del modelo), condiciones (idioma, dominio), coste de implementación (horas estimadas, dependencias, VRAM) y riesgo.
3. Se distingue explícitamente entre evidencia en español jurídico, en inglés jurídico y en otro dominio; no se extrapola sin avisarlo.
4. Hay una sección de lo que NO funciona o no se pudo replicar, o de resultados contradictorios.
5. La recomendación final separa "techo" (qué no se superará con 7B + estas piezas, con justificación) de "mejora barata", y ordena 2-4 mejoras generales por mejora esperada/esfuerzo, con rango de incertidumbre. Las mejoras deben ser generales (aplicables a cualquier consulta), no reglas para casos concretos.
6. Cada afirmación sin fuente verificable se marca [no verificado]. Cuando una página no cargó o un dato no se encontró, se dice [no leído].
7. Se señalan los sesgos habituales de la literatura (benchmarks contaminados, conjuntos pequeños, medir y ajustar en el mismo split) y cómo afectan a la confianza.

## MÉTODO (paso a paso)
1. Planifica 10-15 consultas de búsqueda (WebSearch) cubriendo modelo, dominio e idioma; anótalas.
2. Busca: model cards y papers de Qwen2.5, bge-m3 (M3-Embedding), bge-reranker-v2-m3; benchmarks legales RAG; trabajos sobre RAG jurídico en español; informes de equipos con pipelines similares; documentación de LlamaIndex/LangGraph/Ollama sobre salida estructurada y verificación.
3. Lee las fuentes (WebFetch) en lugar de fiarte del snippet; extrae cifras con su contexto.
4. Rellena la ficha de cada técnica.
5. Contrasta fuentes entre sí; busca evidencia en contra.
6. Sintetiza techo frente a mejora barata y formula la recomendación.

## FORMATO EXACTO DE SALIDA
- Un único documento: `C:\Users\uroa3\AppData\Local\Temp\claude\s\830129319738\scratchpad\pasada2\investigacion2.md`.
- Estructura: (1) Resumen ejecutivo (máx. 12 líneas) con la recomendación; (2) Consultas realizadas; (3) Hallazgos por técnica (fichas); (4) Resultados de referencia con qwen2.5-7b / bge-m3 / bge-reranker-v2-m3 (tabla: fuente, tarea, métrica, valor, idioma); (5) Lo que no funciona o es dudoso; (6) Techo realista frente a mejora barata; (7) 2-4 mejoras recomendadas (mejora esperada, esfuerzo, riesgo, cómo medirla); (8) Bibliografía numerada con enlaces y fecha de consulta.

## QUÉ NO HACER
- No leer ni modificar el repo del proyecto; no tocar datos congelados. No `git push`. No descargar modelos nuevos ni instalar paquetes: solo investigas y recomiendas; cualquier descarga requiere permiso explícito posterior.
- No proponer ajustar el sistema contra el split `test` ya medido ni umbrales calibrados con él; las recomendaciones deben validarse en un conjunto nuevo y no usado.
- No proponer parches por caso concreto.
- No maquillar cifras: no mezclar métricas distintas como comparables, no presentar resultados de modelos grandes como si fueran de 7B, no redondear a favor.
- No inventar fuentes ni cifras. Toda cita con enlace; lo no comprobado, [no verificado]; lo no leído, [no leído].
- Las búsquedas no deben contener datos personales ni nombres del usuario o del proyecto; usa solo términos técnicos genéricos.
- No reproducir texto largo de las fuentes: resume con tus palabras, como mucho una cita corta (<15 palabras) por fuente.
