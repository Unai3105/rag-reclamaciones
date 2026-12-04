# Entorno de la medición test3 (2026-12-04)

Hecho = registrado en el momento de la medición.

- Config: `hibrida_rerank`; split `test3` (40 casos; sha256 `a2af9de1…acb8` = `data/casos_test3.sha256`); una ejecución por variante, sin remedición. Parámetros del LLM fijos en `src/reclamaciones/llm.py` (temperature 0, seed 0, num_predict = MAX_TOKENS_SALIDA), idénticos en ambas variantes y en las mediciones oficiales.
- Ollama 0.40.21; modelo `qwen2.5:7b-instruct`, digest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` (7,6B, Q4_K_M, 4 683 087 332 bytes). Embedder `BAAI/bge-m3`, reranker `BAAI/bge-reranker-v2-m3` (en `entorno` de cada JSON: Python, SO y versiones).
- Rama `feat/mejoras`, commit del run_eval y del gold: `54deb89` (el JSON lo registra como `commit`).
- variante-sin-prompt-a3 = etiqueta `variante-sin-prompt-a3` = commit `107ae285f473de7a4660d39b9d7079ea5c987b5e`.
- variante-con-prompt-a3 = etiqueta `variante-con-prompt-a3` = commit `50bc7fcddbb36150062d1eb1e2d0cac28fa0935d`. Ambos nombres son etiquetas reales.

## Cómo se ejecutó cada variante (lo único que difiere es `src/`)

Los commits de las etiquetas no conocen el split test3 ni su guarda, así que:

1. `git worktree add --detach <dir> 54deb89` (un directorio limpio por variante, fuera del repo).
2. `git checkout <etiqueta> -- src` (deja el `src/` de la variante).
3. `git checkout 54deb89 -- src/reclamaciones/evaluacion.py` (el cargador/guarda de test3; es código de evaluación, no del pipeline).
4. `git diff <etiqueta> -- src` solo muestra `evaluacion.py` (2 líneas: la guarda de remedición también para test3). Entre ambas variantes, `git diff 107ae28 50bc7fc -- src` solo toca `src/reclamaciones/prompts.py` (prompt de extracción).
5. Se ejecutó `eval/run_eval.py` DEL WORKTREE con el Python del venv del repo principal (run_eval antepone el `src/` del worktree a `sys.path`; comprobado que `reclamaciones.prompts` se importa de ahí): `run_eval.py --config hibrida_rerank --split test3 --fecha 2026-12-04 --cache-dir <repo>/.cache --out-dir eval/results_test3/variante-<x>-prompt-a3`.

Estado del árbol registrado: sin-prompt `arbol_sucio=false`; con-prompt `arbol_sucio=true` (esperado: `prompts.py` de la etiqueta difiere de HEAD). Ninguna ejecución falló por infraestructura; no hubo repeticiones. Nota: el digest de Ollama es el actual; no consta el de las mediciones oficiales anteriores (el modelo figura como modificado el día de la medición).
