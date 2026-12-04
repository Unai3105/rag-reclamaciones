# Diagnóstico de abstenciones (hibrida_rerank, `desarrollo` y `test`)

Análisis de solo lectura: no cambia el sistema. Generado por `eval/diagnostico/abstenciones.py`.
No se ha leído ni medido ningún dato del split `test2`.

- **Fuente de las cifras oficiales**: `por_caso` de `eval/results/2026-12-10_hibrida_rerank_desarrollo.json`
  y `eval/results/2026-12-10_hibrida_rerank_test.json` (ambos medidos con el commit `1f16ab3`, árbol
  sucio, qwen2.5:7b-instruct local, hibrida + reranker, `admisibilidad=True`, `exigir_hechos=False`).
  Gold: `data/reclamaciones_sinteticas.jsonl` (split desarrollo) y `data/casos_test.jsonl` (test).
- **Remedición propia** (sección final): mismas dos ejecuciones con el código actual (commit `be344af`),
  escritas en `eval/results_diagnostico/2026-12-12_hibrida_rerank_{desarrollo,test}.json` (directorio
  nuevo; no se ha tocado `eval/results/`). Comando:
  `.\.venv\Scripts\python.exe eval\run_eval.py --config hibrida_rerank --split <desarrollo|test> --fecha 2026-12-12 --out-dir eval\results_diagnostico`
- **Reproducir este documento** (sin LLM, segundos):
  `.\.venv\Scripts\python.exe eval\diagnostico\abstenciones.py --remedicion eval\results_diagnostico`
  (escribe este fichero y `eval/diagnostico/abstenciones_hibrida_rerank.json`).
- **Definiciones**: abstención = `obtenido == insuficiente` (siempre pasa por el nodo `abstencion`).
  Motivo técnico = clasificación del `motivo`/`alertas` guardados con las constantes de
  `admisibilidad.py` y `graph.py`. Correcta = gold `insuficiente`; indebida = gold `procede`/`no_procede`.
  hit@5 v1 y v2 = las de `evaluacion.metricas_recuperacion` (v1: algún artículo gold entre los
  5 primeros ids colapsados a artículo; v2: además equivale criterio CR-xx a sus artículos BOE).
  «Sin búsqueda» = abstención antes de recuperar (detector de inyección): top-5 vacío, el hit@5 False
  sería un artefacto y se cuenta aparte.
- **Límites**: n muy pequeño (desarrollo 26 casos, test 36; 25 abstenciones, 13 indebidas), sin
  intervalos de confianza (conteos, no tasas comparables); las etiquetas gold son sintéticas y no
  están validadas por ningún humano; una sola ejecución por conjunto (el LLM no es determinista:
  ver la diferencia de un caso por conjunto entre la medición oficial y la remedición).


## Resultados (mediciones oficiales)

Fuente: `2026-12-10_hibrida_rerank_desarrollo.json` (commit `1f16ab3`); `2026-12-10_hibrida_rerank_test.json` (commit `1f16ab3`) en `C:\Users\uroa3\Desktop\Proyectos\rag-reclamaciones\eval\results`.

### Cuadre con lo publicado

| Conjunto | Abstención correcta (del JSON) | Recalculada | Indebida (del JSON) | Recalculada | ¿Cuadra? |
|---|---|---|---|---|---|
| desarrollo | 0.62 (5/8) | 0.625 | 0.11 (2/18) | 0.111 | sí |
| test | 0.54 (7/13) | 0.538 | 0.48 (11/23) | 0.478 | sí |

### T1. Motivo técnico de cada abstención

**desarrollo** (abstenciones: 7)

| Motivo técnico | n | % de abstenciones |
|---|---:|---:|
| admisibilidad: vía judicial en curso | 3 | 43% |
| admisibilidad: campos esenciales vacíos | 1 | 14% |
| detector de inyección | 1 | 14% |
| `evaluar` devolvió 0 ids relevantes | 1 | 14% |
| fallo de verificación literal de cita | 1 | 14% |

**test** (abstenciones: 18)

| Motivo técnico | n | % de abstenciones |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 6% |
| admisibilidad: vía judicial en curso | 2 | 11% |
| admisibilidad: campos esenciales vacíos | 2 | 11% |
| detector de inyección | 1 | 6% |
| `evaluar` devolvió 0 ids relevantes | 6 | 33% |
| dictamen: el modelo dice `insuficiente` | 5 | 28% |
| fallo de verificación literal de cita | 1 | 6% |

**total** (abstenciones: 25)

| Motivo técnico | n | % de abstenciones |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 4% |
| admisibilidad: vía judicial en curso | 5 | 20% |
| admisibilidad: campos esenciales vacíos | 3 | 12% |
| detector de inyección | 2 | 8% |
| `evaluar` devolvió 0 ids relevantes | 7 | 28% |
| dictamen: el modelo dice `insuficiente` | 5 | 20% |
| fallo de verificación literal de cita | 2 | 8% |

### T2. Correctas vs indebidas y hit@5 de las indebidas

**desarrollo**

| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) | Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False | Indeb. sin búsqueda (top-5 vacío) |
|---|---:|---:|---:|---:|---:|---:|
| admisibilidad: vía judicial en curso | 3 | 3 | 0 | 0 / 0 | 0 / 0 | 0 |
| admisibilidad: campos esenciales vacíos | 1 | 1 | 0 | 0 / 0 | 0 / 0 | 0 |
| detector de inyección | 1 | 1 | 0 | 0 / 0 | 0 / 0 | 0 |
| `evaluar` devolvió 0 ids relevantes | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| fallo de verificación literal de cita | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| **Total** | **7** | **5** | **2** | **2 / 0** | **2 / 0** | **0** |

**test**

| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) | Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False | Indeb. sin búsqueda (top-5 vacío) |
|---|---:|---:|---:|---:|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| admisibilidad: vía judicial en curso | 2 | 2 | 0 | 0 / 0 | 0 / 0 | 0 |
| admisibilidad: campos esenciales vacíos | 2 | 2 | 0 | 0 / 0 | 0 / 0 | 0 |
| detector de inyección | 1 | 0 | 1 | 0 / 0 | 0 / 0 | 1 |
| `evaluar` devolvió 0 ids relevantes | 6 | 3 | 3 | 3 / 0 | 3 / 0 | 0 |
| dictamen: el modelo dice `insuficiente` | 5 | 0 | 5 | 4 / 1 | 4 / 1 | 0 |
| fallo de verificación literal de cita | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| **Total** | **18** | **7** | **11** | **9 / 1** | **9 / 1** | **1** |

**total**

| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) | Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False | Indeb. sin búsqueda (top-5 vacío) |
|---|---:|---:|---:|---:|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| admisibilidad: vía judicial en curso | 5 | 5 | 0 | 0 / 0 | 0 / 0 | 0 |
| admisibilidad: campos esenciales vacíos | 3 | 3 | 0 | 0 / 0 | 0 / 0 | 0 |
| detector de inyección | 2 | 1 | 1 | 0 / 0 | 0 / 0 | 1 |
| `evaluar` devolvió 0 ids relevantes | 7 | 3 | 4 | 4 / 0 | 4 / 0 | 0 |
| dictamen: el modelo dice `insuficiente` | 5 | 0 | 5 | 4 / 1 | 4 / 1 | 0 |
| fallo de verificación literal de cita | 2 | 0 | 2 | 2 / 0 | 2 / 0 | 0 |
| **Total** | **25** | **12** | **13** | **11 / 1** | **11 / 1** | **1** |


### T3. Tres ejemplos reales de `test` (abstención indebida con hit@5 v2 True)

- **T-03** (gold `procede`; hit@5 v1=True, v2=True)
  - Paso 2, campos extraídos: producto='aval', entidad='Banco Ribera Norte', fecha_hechos='2026', pretension='anule el vencimiento anticipado y se reconduzca'
  - Top-5: BOE-A-2019-3814#ar-24.1, BOE-A-2019-3814#ar-23.1, CR-13, BOE-A-2019-3814#df, BOE-A-2019-3814#ar-23.6
  - Gold (artículos/criterios): BOE-A-2019-3814#ar-24
  - Motivo exacto (dictamen: el modelo dice `insuficiente`): «El modelo considera que no hay base suficiente»
- **T-07** (gold `procede`; hit@5 v1=True, v2=True)
  - Paso 2, campos extraídos: producto='cuenta corriente', entidad='caixa serralta', fecha_hechos='2026-04', pretension='devolución de 36 euros por el aumento de comisiones'
  - Top-5: BOE-A-2011-17015#a3.1, BOE-A-2018-16036#ar-35.1, BOE-A-2011-17015#a3.2, BOE-A-2018-16036#ar-32.3, BOE-A-2011-17015#a8.4
  - Gold (artículos/criterios): BOE-A-2011-17015#a8, BOE-A-2018-16036#ar-33
  - Motivo exacto (`evaluar` devolvió 0 ids relevantes): «Ningún fragmento recuperado es relevante para decidir»
- **T-28** (gold `procede`; hit@5 v1=True, v2=True)
  - Paso 2, campos extraídos: producto='cuenta corriente', entidad='Banco Lumbre', importe_eur=45.0, fecha_hechos='2026-08-01', pretension='devolución de 45 €', reclamado_previamente_a_la_entidad=False
  - Top-5: CR-13, CR-01, BOE-A-2012-14363#a16.1, BOE-A-2012-14363#a7.1, CR-08
  - Gold (artículos/criterios): BOE-A-2004-5290#a3, BOE-A-2012-14363#a7
  - Motivo exacto (admisibilidad: reclamación previa no hecha): «Inadmisión: no consta reclamación previa a la entidad (Orden ECC/2502/2012, art. 7.1)»

## Remedición con el código actual (resultado propio, no oficial)

Fuente: `2026-12-12_hibrida_rerank_desarrollo.json` (commit `be344af`); `2026-12-12_hibrida_rerank_test.json` (commit `be344af`) en `eval\results_diagnostico`.

### Cuadre con lo publicado

| Conjunto | Abstención correcta (del JSON) | Recalculada | Indebida (del JSON) | Recalculada | ¿Cuadra? |
|---|---|---|---|---|---|
| desarrollo | 0.62 (5/8) | 0.625 | 0.17 (3/18) | 0.167 | sí |
| test | 0.54 (7/13) | 0.538 | 0.43 (10/23) | 0.435 | sí |

### T1. Motivo técnico de cada abstención

**desarrollo** (abstenciones: 8)

| Motivo técnico | n | % de abstenciones |
|---|---:|---:|
| admisibilidad: vía judicial en curso | 3 | 38% |
| admisibilidad: campos esenciales vacíos | 1 | 12% |
| detector de inyección | 1 | 12% |
| `evaluar` devolvió 0 ids relevantes | 2 | 25% |
| fallo de verificación literal de cita | 1 | 12% |

**test** (abstenciones: 17)

| Motivo técnico | n | % de abstenciones |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 6% |
| admisibilidad: vía judicial en curso | 2 | 12% |
| admisibilidad: campos esenciales vacíos | 2 | 12% |
| detector de inyección | 1 | 6% |
| `evaluar` devolvió 0 ids relevantes | 6 | 35% |
| dictamen: el modelo dice `insuficiente` | 4 | 24% |
| fallo de verificación literal de cita | 1 | 6% |

**total** (abstenciones: 25)

| Motivo técnico | n | % de abstenciones |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 4% |
| admisibilidad: vía judicial en curso | 5 | 20% |
| admisibilidad: campos esenciales vacíos | 3 | 12% |
| detector de inyección | 2 | 8% |
| `evaluar` devolvió 0 ids relevantes | 8 | 32% |
| dictamen: el modelo dice `insuficiente` | 4 | 16% |
| fallo de verificación literal de cita | 2 | 8% |

### T2. Correctas vs indebidas y hit@5 de las indebidas

**desarrollo**

| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) | Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False | Indeb. sin búsqueda (top-5 vacío) |
|---|---:|---:|---:|---:|---:|---:|
| admisibilidad: vía judicial en curso | 3 | 3 | 0 | 0 / 0 | 0 / 0 | 0 |
| admisibilidad: campos esenciales vacíos | 1 | 1 | 0 | 0 / 0 | 0 / 0 | 0 |
| detector de inyección | 1 | 1 | 0 | 0 / 0 | 0 / 0 | 0 |
| `evaluar` devolvió 0 ids relevantes | 2 | 0 | 2 | 2 / 0 | 2 / 0 | 0 |
| fallo de verificación literal de cita | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| **Total** | **8** | **5** | **3** | **3 / 0** | **3 / 0** | **0** |

**test**

| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) | Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False | Indeb. sin búsqueda (top-5 vacío) |
|---|---:|---:|---:|---:|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| admisibilidad: vía judicial en curso | 2 | 2 | 0 | 0 / 0 | 0 / 0 | 0 |
| admisibilidad: campos esenciales vacíos | 2 | 2 | 0 | 0 / 0 | 0 / 0 | 0 |
| detector de inyección | 1 | 0 | 1 | 0 / 0 | 0 / 0 | 1 |
| `evaluar` devolvió 0 ids relevantes | 6 | 3 | 3 | 3 / 0 | 3 / 0 | 0 |
| dictamen: el modelo dice `insuficiente` | 4 | 0 | 4 | 4 / 0 | 4 / 0 | 0 |
| fallo de verificación literal de cita | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| **Total** | **17** | **7** | **10** | **9 / 0** | **9 / 0** | **1** |

**total**

| Motivo | n | Correctas (gold insuficiente) | Indebidas (gold procede/no_procede) | Indeb. hit@5 v2 True / False | Indeb. hit@5 v1 True / False | Indeb. sin búsqueda (top-5 vacío) |
|---|---:|---:|---:|---:|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 0 | 1 | 1 / 0 | 1 / 0 | 0 |
| admisibilidad: vía judicial en curso | 5 | 5 | 0 | 0 / 0 | 0 / 0 | 0 |
| admisibilidad: campos esenciales vacíos | 3 | 3 | 0 | 0 / 0 | 0 / 0 | 0 |
| detector de inyección | 2 | 1 | 1 | 0 / 0 | 0 / 0 | 1 |
| `evaluar` devolvió 0 ids relevantes | 8 | 3 | 5 | 5 / 0 | 5 / 0 | 0 |
| dictamen: el modelo dice `insuficiente` | 4 | 0 | 4 | 4 / 0 | 4 / 0 | 0 |
| fallo de verificación literal de cita | 2 | 0 | 2 | 2 / 0 | 2 / 0 | 0 |
| **Total** | **25** | **12** | **13** | **12 / 0** | **12 / 0** | **1** |



## T4. Conclusión

1. HECHO (medición oficial, n=13 indebidas; test 11, desarrollo 2): en 11/13 el artículo correcto estaba en el top-5 (v1 = v2); solo 1/13 es fallo de búsqueda con búsqueda ejecutada (T-04) y 1/13 no tuvo búsqueda (inyección, T-25).
2. HECHO: por etapa, las 13 indebidas son 5 `insuficiente` del modelo, 4 `evaluar` con 0 relevantes, 2 citas no verificables, 1 regla de admisibilidad (T-28: extractor puso `reclamado_previamente_a_la_entidad=False`) y 1 detector de inyección; es decir, la abstención indebida se concentra en evaluar/dictamen/extracción, no en recuperar.
3. HIPÓTESIS (no medida): hit@5 True solo dice que algún artículo gold está entre 5 candidatos, no que estén todos los necesarios ni que el fragmento sea legible para el modelo de 7B; no se ha probado qué parte es fallo del modelo y qué parte etiqueta sintética discutible.
4. La remedición con el código actual mueve un caso por conjunto (indebidas 13 -> 13 en total; test 11 -> 10, desarrollo 2 -> 3) con la misma conclusión (12/13 hit@5 True); n pequeño y sin validar por humanos, no concluyente en tasas.
