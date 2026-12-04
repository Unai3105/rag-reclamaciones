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

