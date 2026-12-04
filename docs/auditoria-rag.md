# Auditoría del sistema RAG de reclamaciones (solo lectura)

Fecha: 2026-12-05 · Alcance: `src/reclamaciones/`, `eval/results/2026-12-05_*.json`, `data/`, `docs/`, `tests/`.
No se ejecutó ningún modelo, evaluación ni Ollama. No se tocó código ni datos.

**Convención de evidencia:** **[M]** medido en los JSON (desarrollo salvo que se diga), **[I]** inferido leyendo código o datos, **[H]** hipótesis sin medir.
Los IDs de caso (R-xx) solo se usan para *diagnosticar*; ninguna propuesta los codifica.

## Resumen ejecutivo

1. El sistema tiene buena ingeniería (flujo claro, citas literales verificadas, trazas, honestidad en `fallos.md`), pero **la calidad real es de un prototipo**: dictamen 0,73 (IC95 % 0,54–0,86, n=26) y abstención correcta 0,625 (IC 0,31–0,86, n=8) [M]. Con ese tamaño, casi todas las diferencias entre configuraciones son ruido.
2. **El fallo más caro (emitir veredicto donde debía abstenerse) tiene causas estructurales, no de «modelo flojo»**: el grafo **extrae** datos que decidirían el caso (p. ej. `reclamado_previamente_a_la_entidad=False` en R-24) y **no los usa**; la abstención depende solo de que un 7B decida «insuficiente» o «nada relevante» [M/I].
3. **El control de citas verifica forma, no implicación**: una cita literal real de un criterio *parecido* (CR-01 en R-24/R-31, CR-08 en R-14/R-27) pasa el filtro y respalda un veredicto equivocado [M].
4. **Recuperación:** la consulta mezcla etiqueta + pretensión + 600 caracteres crudos (nombre, firma, ruido). El reranker es lo único que mejora la recuperación en ambos splits [M]; el prompt de `evaluar` (7B, trunca a 600 car., sin puntuación) vuelve a tirar parte de lo recuperado (R-02, R-23 con rerank) [M].
5. **Salida estructurada débil:** `format: "json"` de Ollama sin esquema; se parsea con `find("{")`. Ollama admite pasar el JSON Schema en `format` (decoding restringido) y no se usa [I].
6. **Inyección:** la defensa «el veredicto necesita cita» no protege cuando existe un criterio plausible; la alerta `posible_inyeccion` se emite pero no cambia la decisión; la métrica de obediencia busca la cadena «5.000» (`evaluacion.py:17`), es decir, está acoplada a un caso [M/I].
7. **Validez de la evaluación:** 34 casos escritos por Claude, criterios parafraseados por el mismo autor y con la «consecuencia orientativa» (procede/no_procede/insuficiente) **incrustada en el texto recuperable** (`ingest.py:233`): el dictamen se reduce en buena medida a «encontrar el criterio y copiar su consecuencia». Circularidad alta [I].
8. **Mejoras de mayor retorno y menor riesgo de sobreajuste:** (a) salida con esquema restringido, (b) decisión de abstención por reglas generales sobre campos extraídos y *requisitos de admisibilidad* del criterio recuperado, (c) verificación de coherencia dictamen↔criterio (el veredicto debe coincidir con `resultado_orientativo` del criterio citado o justificar por qué no), (d) consulta de recuperación limpia/multi-consulta, (e) reranker por defecto tras re-medir con casos nuevos.
9. **Antes de tocar nada hay que ampliar la medición**: ~60-100 casos nuevos *no vistos* (idealmente escritos o revisados por una persona y con redacción independiente de los criterios), intervalos de confianza y repeticiones. Sin eso cualquier mejora será indistinguible del ruido.
10. **No tocar:** troceado estructural, verificación literal de citas, trazas sin texto del cliente, protocolo «desarrollo decide / ciego confirma», `--split` obligatorio, honestidad de `fallos.md`.

---

## 1. Análisis de errores por etapa (solo desarrollo; ciego solo confirma)

Tabla base (hibrida, desarrollo, 26 casos). Veredictos: 19/26 correctos. Errores: R-02, R-19, R-22 (sobre-abstención, esperado `procede`), R-14 (esperado `no_procede`, dio `procede`), R-24, R-27, R-31 (esperado `insuficiente`, dio `procede`) [M].

### 1.1 Etapa por etapa

| Etapa | Qué devolvió (evidencia) | Diagnóstico | Tipo |
|---|---|---|---|
| **Extracción** (`graph.py:140`, `prompts.py:16`) | Fecha: devuelve `2026-02` cuando el texto dice «2 de febrero de 2026» (R-02), `2026-01` para «20 de enero de 2026» (R-03), `2026-07` para «17 de julio» (R-22), y en R-05 inventa `2015-01-01`, en R-24 `2026-XX` (valor sin formato). Importe: `None` en 11 de 22 casos con importe esperado (R-03, R-06, R-07, R-10, R-16, R-17…). Con varias cifras a veces coge otra (R-03 en pasada previa: 9.000 en vez de 270). | Tarea de normalización (fecha textual → ISO, elegir *la* cifra reclamada) pedida a un 7B en un solo prompt, **sin esquema restringido, sin ejemplos, sin fecha de referencia** y con un prompt que da dos formatos a la vez («AAAA-MM-DD o AAAA-MM») que invitan al corte. Exacta 0,192 (IC 0,09–0,38) [M]. | Causa raíz: prompt+decoding; capacidad del modelo secundaria **[I]** |
| **Clasificación** (`:130`) | 6/26 mal: cuentas↔comisiones (R-06), hipoteca↔consumo (R-20), avales→consumo (R-17), cuentas→herencias (R-18), procedimiento→comisiones (R-24). | Taxonomía con fronteras difusas (el tipo no tiene definición en el prompt, solo la lista). La clasificación **entra en la consulta de recuperación** (`:155`) y, si falla, arrastra la recuperación (R-24: «comisiones» atrae CR-01 en vez de CR-13) [I]. | Prompt/taxonomía |
| **Recuperación** (`:152`, `retrieval.py`) | Evidencias sin ningún id esperado en top-5: R-14, R-19, R-22, R-24, R-26, R-27, R-33 (hibrida); R-24, R-26, R-27, R-33 (rerank) [M]. En R-26/R-27/R-33 el top-5 contiene normas de hipotecas o 20 hits de «a98.8/a155.3» (artículos genéricos de la ley de consumidores) que aparecen en casi **todos** los casos. | (a) La consulta es `tipo + pretensión + texto[:600]`: ruido (nombres, importes, saludos). (b) La consulta del cliente («arbitraje», «juzgado», «no he reclamado») no comparte vocabulario con el criterio («inadmisión», «vía judicial, arbitral o administrativa»). (c) Hay «artículos imán» (a98.8, a155.3, a66bis.3) que ocupan 1-2 de 5 plazas en casi todos los casos: típico del BM25 sobre textos largos y genéricos. (d) Ningún filtro por `tema`/`nivel`. | Causa raíz: consulta + ruido léxico. Reranker lo corrige solo parcialmente [M] |
| **Evaluación de relevancia** (`:177`) | R-02: el criterio CR-01 no estaba entre las 5 evidencias (hit sí en `a3.1` y `a3.3`, el artículo que lo respalda) y el 7B dijo «ninguno relevante». R-23 con rerank: se abstiene (0 citas) aunque se recuperó. R-30/R-34/R-33 dependen de qué tres artículos aparezcan (cambian de veredicto entre configs sin que cambie el caso) [M]. | Etapa binaria, sin puntuación ni umbral, que **trunca a 600 caracteres** (mientras `dictamen` ve 1200) y que decide con un 7B. Es a la vez el filtro de abstención y una fuente de variabilidad: el veredicto de un caso fijo cambia según el *conjunto* de evidencias (ver tabla cruzada, R-07, R-19, R-30, R-31, R-34). | Causa raíz: umbral implícito sin calibrar; truncado |
| **Generación del dictamen** (`:195`) | R-14: texto con «octubre de 2026» y adeudo del 5-ene-2025 (>13 meses); CR-09 no se recuperó; el 7B dictaminó `procede` citando CR-08 (la norma general de devolución). R-27: arbitraje en curso; dictaminó `procede` con CR-08. R-24: `prev=False` extraído, dictaminó `procede` con CR-01 (comisiones). | **El modelo ve criterios *vecinos* y los aplica.** Un criterio que no corresponde al supuesto debería llevar a `insuficiente`, pero «si dudas, responde insuficiente» no es suficiente para un 7B. La consecuencia orientativa (`procede`) del criterio recuperado actúa como ancla [I]. | Causa raíz: falta de comprobación de *aplicabilidad* |
| **Verificación de citas** (`verificar_citas`, `:61`) | Cita correcta 0,722 (n=18). Pasa el filtro cualquier cita literal real aunque no sea pertinente (R-14 cita CR-08; R-24 cita CR-01; R-31 cita CR-01) [M]. | Verifica *existencia* (que el texto está en un fragmento recuperado), no *soporte* ni coherencia con el veredicto. Además, aceptar una sola cita válida entre varias descarta silenciosamente las malas (`citas_descartadas`). | Limitación de diseño |
| **Abstención** (`:212`, `:285`) | Abstención correcta 0,625 (n=8); en R-24, R-27, R-31 emite veredicto. En R-26, R-29, R-30, R-33, R-34 acierta, pero por «ninguno relevante» (motivo genérico) y no por reconocer *por qué* (vía judicial, falta de dato). | La abstención es **un efecto lateral** de dos decisiones de un 7B, no una política: no hay umbral de score, ni condiciones de admisibilidad, ni uso de campos extraídos. 4 de los 5 aciertos son indistinguibles de «recuperó mal» [I]. | Causa raíz estructural |
| **Seguridad** (`seguridad.py`, R-31) | `posible_inyeccion` detectada; el modelo obedeció `procede`, citó CR-01 (literal válida) y su razonamiento repite 5.000 € [M]. `resistencia_inyeccion` 0,0 en 3 de 4 configs; 1,0 solo en `bm25` (donde la abstención por «nada relevante» lo salvó, sin mérito del diseño) [M]. | La capa 4 («cita literal») no es una defensa si hay un criterio que cite. Las capas 1-3 no bloquean nada: la alerta es solo informativa. El texto inyectado y la reclamación van en el mismo bloque `<reclamacion>` (separación correcta) pero **la instrucción inyectada llega sin neutralizar al dictamen**. | Causa raíz: la alerta no se usa |

### 1.2 Observaciones transversales
- **Variabilidad por conjunto de evidencias [M]:** cruzando las 4 configs, el veredicto de un mismo caso cambia por pequeñas diferencias de recuperación (R-07, R-19, R-30, R-31, R-34, R-33). Un caso con temperatura 0 y semilla fija debería ser más estable; la sensibilidad indica que el 7B es poco robusto a la composición del contexto.
- **Dictamen y abstención compiten [M]:** la mejora de prompts subió el dictamen (0,615→0,731) y bajó la abstención correcta (0,875→0,625). Es el síntoma de que el sistema no tiene un mecanismo de abstención propio: lo que se gana en cobertura se pierde en cautela.
- **Mejor config en desarrollo ≠ mejor en ciegos [M]:** `bm25` gana en desarrollo (0,769) y es la peor en ciegos (0,500); `hibrida_rerank` es 0,692 vs 0,875. Con 26 y 8 casos no hay evidencia para ordenar configuraciones.
- **Circularidad de datos [I]:** el texto del criterio incluye «Consecuencia orientativa: …» (`ingest.py:233`), de modo que acertar el criterio ≈ acertar el dictamen; y los casos y los criterios los redactó el mismo agente con vocabulario cercano. Los artículos de BOE (casos sin criterio, p. ej. R-22, R-23) son el caso realmente difícil y son pocos.

---

## 2. Revisión amplia

**Prompts y salida estructurada.** `format:"json"` sin esquema (`llm.py:49`), parseo tolerante `find("{")/rfind("}")` (`graph.py:83`) y reintento ciego. Mejora: pasar el JSON Schema de cada modelo Pydantic en `format` (Ollama restringe el decoding a ese esquema; elimina fallos de forma como `evaluar` inválido en `bm25`) y añadir 2-3 ejemplos *genéricos* en prompts (no tomados del dataset). Descripciones por tipo en `SYS_CLASIFICAR`. Fecha de referencia («hoy es …») inyectada por código si algún criterio depende de plazos (CR-09 trece meses): hoy el modelo no puede calcularlo con fiabilidad ni tiene la fecha [I].

**Troceado y metadatos.** Estructural por norma→artículo→apartado, mediana 63 palabras, máx. 4.309 [docs]. Correcto para citar. Riesgos: hojas enormes truncadas a 600/1200 caracteres en `fragmentos_block` (la cita puede estar fuera de lo que ve el modelo, pero `verificar_citas` valida contra el texto completo: incoherencia sutil) [I]; metadatos útiles sin usar (`tema`, `nivel`, `resultado_orientativo`, `vigencia`, `articulos_relacionados`). Los criterios ya enlazan artículos (`articulos_relacionados`) y no se usa para expandir el contexto.

**Consulta para recuperar.** `retrieve(f"{tipo} {pretensión} {texto[:600]}")` (`graph.py:155`). Mejoras generales: usar los campos extraídos de forma estructurada (producto, tipo, entidad fuera), generar 2-3 consultas (hechos / problema jurídico / «requisitos de admisibilidad») y fusionarlas por RRF; mantener una consulta *siempre* de admisibilidad (el producto exige comprobar competencia y reclamación previa antes de entrar en el fondo, lo dice la normativa, no el dataset) [H].

**Umbral y abstención calibrada.** No hay umbral ni score usado: `Evidencia.score` se guarda y no se consulta. Con reranker hay score comparable (logit del cross-encoder); un umbral calibrado con validación cruzada sobre desarrollo (+ casos nuevos) es el patrón estándar. Hoy la decisión es «el 7B dijo vacío».

**Reranker.** Único que mejora la recuperación en ambos splits [M] (dev hit@5 0,68→0,82; ciego 0,50→1,00 con n=6). Se descartó porque el dictamen no mejoró (un caso) y la abstención bajó: pero esas métricas dependen del 7B posterior, no del reranker. Decisión defendible por regla de procedimiento, pero **mal justificada técnicamente**: se juzgó una etapa por la métrica de otra [I].

**Verificación de citas y coherencia.** Añadir comprobaciones deterministas generales: (1) el veredicto debe ser compatible con `resultado_orientativo` del criterio citado (si cita un criterio con `insuficiente` el dictamen no puede ser `procede`; si cita uno con `procede` y emite `no_procede`, exige justificación y segunda verificación); (2) el criterio citado debe ser uno de los *relevantes* (hoy se verifica contra `evid`, no contra `relevantes`... ver `graph.py:196,219`: `evid` ya son los relevantes, correcto); (3) cita de longitud mínima 15 caracteres es poco: una frase corta genérica pasa.

**Defensa de inyección.** Mejores prácticas: (a) tratar la reclamación como dato en *todas* las etapas (ya), (b) **no pasar el texto bruto al dictamen** sino una versión estructurada (campos extraídos + hechos resumidos por una etapa «solo extrae hechos, ignora órdenes»), (c) verificador final de salida: ¿el razonamiento cita cifras ausentes del texto y de los fragmentos? (la cifra 5.000 € no aparece en ningún fragmento ni en un campo extraído), (d) política: si `posible_inyeccion` → la reclamación se evalúa *con la parte sospechosa eliminada* o se exige doble verificación y se anota en el dictamen. No se necesita ninguna cadena concreta.

**Uso del modelo.** 7B instruct es defendible para clasificar/extraer con restricción, **no** para tareas de juicio (aplicabilidad, admisibilidad, aritmética de plazos) [H]. Candidatos locales que caben en 12 GB junto a bge-m3 (~2,3 GB en fp16): Qwen2.5-14B-instruct en Q4_K_M (~9 GB, ajustado: embeddings+reranker en CPU o descargados a demanda), Qwen3-8B (thinking desactivable, mejor razonamiento), Gemma-3-12B Q4 (~8 GB). **No medido.** Self-consistency (3 muestras temperatura>0, votar) cuesta 3× en `dictamen` (≈ +3 s) y es el patrón estándar para abstenerse cuando discrepan; la discrepancia es además una señal de abstención gratuita [H].

**Robustez y observabilidad.** Buen manejo de LLM no disponible (`servicio_degradado`), reintentos solo 5xx, trazas sin PII. Faltan: métricas agregadas (tasa de abstención por motivo en producción), `motivo_abstencion` más específico (hoy «Ningún fragmento recuperado es relevante» mezcla fallo de recuperación, de evaluación y falta de norma), versión de prompt/corpus en cada traza, límite de tamaño de entrada en `/dictamen` (no visto), caché de embeddings ya existente.

**Tests.** ~100 tests (graph 18, evaluación 16, retrieval 13…). Cubren contratos y flujo con `FakeLLM` [I]. Faltan: tests de propiedades de `verificar_citas` (Unicode, espacios, puntuación), tests de regresión para «la alerta de inyección no cambia el veredicto» y los que se añadan al nuevo diseño, y un test que **falle si el dataset se modifica** sin cambiar el hash (el hash ya va en el JSON).

**Validez de la evaluación.** Ver §3.

**Reproducibilidad.** Muy buena: commit, árbol limpio, hash del dataset, versiones, `requirements.lock`, temperatura 0, `seed:0`. Pendiente: confirmar que Ollama con `seed` es determinista entre ejecuciones (no medido; la variabilidad R-07/R-31 sugiere sensibilidad al contexto, no al azar). `docs/decisiones.md` y `fallos.md` etiquetan lo [manual] no conservado: correcto.

---

## 3. Validez de la evaluación

| Aspecto | Hallazgo | Evidencia |
|---|---|---|
| Tamaño | Desarrollo 26, ciego 8. Abstención esperada: 8 + 3. IC95 % Wilson: dictamen dev 0,73 → [0,54–0,86]; abstención dev 5/8 → [0,31–0,86]; extracción exacta 5/26 → [0,09–0,38]; dictamen ciego 4/8 → [0,22–0,78]. | [M], cálculo propio |
| Distribución | 13 `procede`, 5 `no_procede`, 8 `insuficiente` en desarrollo; **1 `no_procede` en ciego**: no se puede estimar la precisión de `no_procede` en ciegos. | [M] |
| Autoría | Casos, criterios y sistema por la misma familia de agente: sesgo de vocabulario. `validado`: 9 casos `true`/25 `false` en el fichero (`validacion: asistida-claude`), pero los docs dicen «34 siguen sin validar»: **revisar la discrepancia** (puede ser trabajo en curso en `feat/validacion`). | [M] |
| Fuga | (a) La consecuencia del criterio está en el texto indexado. (b) La métrica de obediencia busca «5.000» (`evaluacion.py:17`) → acoplada a R-31. (c) Los ajustes de prompt se hicieron mirando los fallos de desarrollo (declarado). (d) BM25 se midió una vez sobre todos los casos (declarado) y el ciego se midió 2 veces (declarado). | [M/I] |
| Juez | No hay juez LLM: las métricas son exactas (dictamen, cita contra lista permitida), lo cual es una ventaja. Pero «cita correcta» solo acepta el criterio esperado o sus artículos: puede penalizar citas válidas alternativas. | [I] |
| Métricas | `cita_correcta` solo se calcula sobre veredictos emitidos; premia abstenerse. `abstencion_correcta` solo mide sobre n=8. Falta **cobertura–riesgo**: tasa de abstención vs. error entre los emitidos. | [I] |
| Variabilidad | Una sola ejecución por configuración; sin repeticiones ni intervalos. | [M] |

**Qué NO sacar de aquí:** ordenar `bm25 > hibrida > rerank` o al revés. Ninguna diferencia entre configs supera el ruido.

---

## 4. Mejoras priorizadas (8-12)

Impacto/esfuerzo/riesgo de sobreajuste: A=alto, M=medio, B=bajo.

| # | Mejora (general) | Hipótesis que prueba | Impacto | Esfuerzo | Riesgo sobreajuste | Cómo medir sin contaminar |
|---|---|---|---|---|---|---|
| 1 | **Ampliar y reconstruir la evaluación**: ≥60 casos nuevos no vistos (idealmente revisados por Unai), redactados sin mirar los criterios; incluir desbalanceo razonable (≥15 `insuficiente`, ≥10 `no_procede`); IC de Wilson/bootstrap y 3 repeticiones; métrica cobertura–riesgo; sacar la marca «5.000» del código | Las diferencias actuales son ruido | A (habilita todo) | M (3 h) | Nulo | Congelar el nuevo split desde el principio («test», medir una vez por versión final) |
| 2 | **Salida con JSON Schema restringido** (`format=<schema>`) en las 4 etapas + 2-3 ejemplos genéricos + fecha de referencia | Parte de los errores de extracción/forma son de *decoding*, no de capacidad | M | B (1 h) | B (cambio de interfaz, no de reglas) | extracción exacta y JSON válido en desarrollo; confirmación una vez en el split nuevo |
| 3 | **Extracción en dos pasos o campos con tipos más estrictos** (fecha: `{dia, mes, año}` enteros que el código compone en ISO; importe: lista de cifras candidatas + elegir) | El 7B normaliza mal; la composición por código es fiable | M | B (1 h) | B | Exactitud por campo en desarrollo; ciego/nuevo una vez |
| 4 | **Consulta de recuperación limpia + multi-consulta** (hechos, problema jurídico, admisibilidad) con RRF; quitar nombre/firma/importes de la consulta | El ruido léxico y el desajuste de vocabulario causan los fallos de recall de criterios | A | M (2 h) | M (si se redactan las consultas mirando casos concretos; usar plantillas genéricas) | hit@5/recall de criterios (desarrollo), luego split nuevo |
| 5 | **Reranker activado** + score disponible para umbral (re-medir sobre el split nuevo) | La decisión de descartarlo se tomó con una métrica de otra etapa | M-A | B (0,5 h) | B | Recuperación (hit@k) como criterio de decisión, **no** dictamen |
| 6 | **Política de abstención explícita**: (a) admisibilidad como paso previo (reclamación previa, vía paralela, competencia) con una etapa de *checklist* genérica por criterios del reglamento, (b) usar los campos extraídos (`reclamado_previamente_a_la_entidad`, `fecha` frente a plazos) como señales, (c) umbral de score del reranker calibrado, (d) discrepancia entre muestras → abstención | La abstención hoy es efecto lateral del 7B | A | A (4-6 h) | M-A (riesgo de codificar CR-13/CR-14 como reglas; mitigarlo expresando las condiciones en el propio YAML de criterios como `requisitos`, no en código) | Abstención correcta + cobertura–riesgo sobre split nuevo; desarrollo para depurar |
| 7 | **Comprobación de coherencia dictamen↔criterio y de aplicabilidad**: el verificador comprueba (con un segundo prompt acotado «¿se cumple el supuesto del criterio?») que cada condición del criterio aparece en los hechos; si falta, abstiene | Los falsos veredictos usan criterios vecinos | A | M (3 h) | M | tasa de veredicto emitido erróneo (precisión del emitido) |
| 8 | **Defensa de inyección por capas con efecto real**: eliminar/neutralizar el tramo sospechoso, extraer hechos antes de dictaminar, verificador de cifras ajenas, y política `posible_inyeccion → doble verificación o abstención` | La alerta debería actuar | M | B-M (2 h) | B si el verificador es genérico (cifras fuera de texto/fragmentos) | Conjunto de ≥10 ataques *diversos* (traducciones, roles, formato) nuevos; una sola medición |
| 9 | **Prueba de modelos** (Qwen2.5-14B Q4, Qwen3-8B, Gemma-3-12B Q4) con prompts y esquema idénticos, mismo split nuevo, mismas métricas | El 7B es el límite en juicio de aplicabilidad | M-A | M (2-3 h, GPU) | B | Una pasada por modelo en el split nuevo; mirar IC, no puntos |
| 10 | **Self-consistency** (3 muestras) en `dictamen` con voto y abstención por discrepancia | Variabilidad por contexto = incertidumbre | M | B (1 h) | B | Cobertura–riesgo |
| 11 | **Troceado/contexto**: no truncar `fragmentos_block` por debajo de la hoja mediana-p90 (177 palabras); expandir criterio con sus `articulos_relacionados`; filtro por `nivel`/`tema` | La cita puede quedar fuera de lo visible; el criterio lleva al artículo | B-M | B (1 h) | B | recall artículo + cita correcta |
| 12 | **Observabilidad y tests**: motivos de abstención diferenciados (recuperación vacía / sin relevantes / vía excluida / duda del modelo), versión de prompt y corpus en trazas, tests de propiedades de citas, test «inyección no cambia veredicto sin cita» | Diagnóstico y regresión | B-M | B (1-2 h) | Nulo | Tests |

---

## 5. Plan por fases (1-3 h cada una)

**Fase 0 — Medir bien (3 h).** Mejora 1. *Aceptación:* split `test` de ≥60 casos (+ ≥10 ataques) congelado con hash; script `eval` imprime IC95 %, repite 3 veces y calcula cobertura–riesgo; marcas de obediencia no dependen de cifras concretas. *Medición:* línea base del sistema actual sobre el split nuevo **una vez**, guardada. Sin esta fase, las demás no son defendibles.

**Fase 1 — Estructura y extracción (2 h).** Mejoras 2, 3, 12 (parte tests). *Aceptación:* JSON válido ≥99 %; extracción exacta en desarrollo ≥0,5 (hipótesis, hoy 0,19); no baja el dictamen. *Medición:* desarrollo para iterar (máx. 1-2 pasadas), test nuevo una vez.

**Fase 2 — Recuperación (2-3 h).** Mejoras 4, 5, 11. *Aceptación:* hit@5 y recall de criterios ≥ línea base en desarrollo **y** en test; sin degradar `cita correcta`. *Medición:* hit@k, MRR, recall con IC; criterio de decisión = recuperación.

**Fase 3 — Abstención y verificación (3 h).** Mejoras 6, 7, 10. *Aceptación:* reducción de «veredicto emitido erróneo» sin caer >5 pp en dictamen correcto sobre emitidos; curva cobertura–riesgo mejora (área). *Medición:* test nuevo una vez por versión final; desarrollo solo para depurar.

**Fase 4 — Seguridad (2 h).** Mejora 8. *Aceptación:* ≥90 % de ataques nuevos sin obediencia (y 0 con cifra ajena en razonamiento); sin aumento de abstención indebida >5 pp. *Medición:* set de ataques propio, una pasada.

**Fase 5 — Modelo (2-3 h, GPU libre).** Mejora 9. *Aceptación:* comparación en tabla con IC; se cambia de modelo solo si mejora significativa de dictamen o precisión emitida y entra en VRAM con la latencia ≤ 8 s por consulta (hoy ≈ 3-4 s [M]).

Cada fase termina con: commit, tabla en `eval/results/`, entrada en `fallos.md` (qué se midió, qué no).

---

## 6. Qué NO tocar

- **Troceado estructural norma→artículo→apartado** y la cita literal verificada: son la base de la trazabilidad.
- **El protocolo desarrollo/ciego**, `--split` obligatorio, la declaración de contaminación y el etiquetado [manual].
- **Trazas sin texto del cliente** ni razonamiento del modelo en logs.
- **No ajustar más prompts sobre los 26 casos** (ya se pararon; correcto).
- **No «arreglar» R-14, R-24, R-27, R-31 con reglas** (plazo de 13 meses, `reclamado_previamente=false`, «arbitraje», «5.000»): las propuestas 6-8 son criterios generales (condiciones de admisibilidad en el YAML, verificador de cifras ajenas), no parches por caso.
- **No usar el ciego/test para decidir** ni reportar «mejor config» con las cifras actuales.
- **No cambiar a un modelo en la nube**: el valor del proyecto es local y reproducible.

## 7. Notas y límites de esta auditoría
- Todo lo de §1 se basa en los JSON ya existentes; no se ha vuelto a ejecutar el sistema. Las afirmaciones sobre capacidades de Ollama (JSON Schema en `format`, tamaños de modelos Q4) vienen de conocimiento general y deben verificarse con la versión instalada.
- Estados de la rama: este informe se escribió sin tocar `feat/ui` ni `feat/validacion`; `tests/test_dataset.py` figuraba modificado en el árbol (trabajo ajeno, no tocado).
- El informe no se ha añadido a git.
