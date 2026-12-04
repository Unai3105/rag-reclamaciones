# test3: resultados de la comparación `sin-prompt-a3` vs `con-prompt-a3`

Hecho = lo que dicen los ficheros de `eval/results_test3/`; hipótesis = marcada como tal. Una sola ejecución por variante (2026-12-04, config `hibrida_rerank`, `qwen2.5:7b-instruct`). Entorno y modo exacto de ejecución: `eval/results_test3/ENTORNO.md`. Tablas completas: `eval/results_test3/comparacion_test3.md` (generado por `eval/diagnostico/comparar_test3.py`).

## Conclusión (5 líneas)

1. Hecho: dictamen correcto 0,575 (23/40) sin el prompt y 0,550 (22/40) con él; la diferencia pareada es −0,025 (IC95 bootstrap [−0,175; 0,125]) y McNemar exacto da p = 1,000 (b=5, c=4).
2. Hecho: con el prompt hay 2 False espurios en «no consta» frente a 1 (más 2 True espurios frente a 0); la regla pre-registrada no se cumple en ninguna de sus tres condiciones y **queda `variante-sin-prompt-a3`**.
3. Hecho: la variante elegida acierta 0,575 [Wilson 0,42-0,72] frente a un baseline mayoritario de 0,500 (todo `insuficiente`); el intervalo incluye el baseline, así que no se puede afirmar que lo supere.
4. Hecho: el prompt de A3 cambia el reparto de abstenciones (admisibilidad «reclamación previa no hecha»: 2 → 8, de ellas 2 indebidas); hipótesis: el prompt desplaza la decisión hacia `false`/`true` donde antes salía `null`, sin ganancia neta de dictamen.
5. Hipótesis: con n=40, 8 casos discordantes y una clase de 8 casos, una diferencia real de unos pocos puntos no se habría detectado; «sin diferencia significativa» no es «equivalentes».

## Reparto del gold (40 casos, tras consenso A=B y arbitraje de Unai de 8)

| dimensión | reparto |
|---|---|
| veredicto | insuficiente 20, procede 12, no_procede 8 |
| estrato de reclamación previa (gold) | no_consta 25 (de ellos, 24 «no_se_dice» y 1 contradictoria en el diseño), ya_reclame 9, no_reclame 6 |
| vía judicial (gold) | null 33, false 4, true 3 |
| baseline mayoritario | **50 %** (clase `insuficiente`, 20/40) |

**Desequilibrio de clases y baja potencia, declarados:** la clase mayoritaria es la mitad del conjunto y `no_procede` solo tiene 8 casos; las subclases (`no_reclame` 6, `ya_reclame` 9, vía judicial true 3) son demasiado pequeñas para conclusiones por subgrupo. Se decidió medir test3 tal cual, sin casos añadidos. Gold distinto de la especificación en 7 casos de dictamen (4 por consenso A=B, 3 por arbitraje) y 1 de `reclamado_previamente`: `data/test3-erratas.md`.

## Tabla por variante

| métrica | sin-prompt-a3 | con-prompt-a3 |
|---|---|---|
| dictamen correcto | 0,575 (23/40) [0,42-0,72] | 0,550 (22/40) [0,40-0,69] |
| abstenciones totales | 16 | 18 |
| abstención correcta (gold insuficiente) | 12/20 | 12/20 |
| abstención indebida (gold con veredicto) | 4/20 | 6/20 |
| cita v1 / v2 (sobre dictámenes emitidos) | 0,542 / 0,625 (n=24) | 0,591 / 0,636 (n=22) |
| «no consta» (gold null, n=25): null acertado | 24/25 | 21/25 |
| «no consta»: False espurios / True espurios | 1 / 0 | 2 / 2 |
| hit@1 / hit@3 / hit@5 / MRR (recuperación, 40 casos: todos tienen referencias gold) | 0,375 / 0,600 / 0,700 / 0,492 | 0,400 / 0,575 / 0,650 / 0,490 |
| JSON válido del LLM | 139 llamadas, 0 inválidas | 131 llamadas, 0 inválidas |

(Recuperación tal cual de `run_eval`, consulta del grafo, top_k=5.)

## Pareado (dictamen)

| grupo | n | acierto sin | acierto con | b | c | McNemar p | dif. [IC95 bootstrap] |
|---|---|---|---|---|---|---|---|
| global | 40 | 0,575 | 0,550 | 5 | 4 | 1,000 | −0,025 [−0,175; 0,125] |
| procede | 12 | 0,667 | 0,667 | 1 | 1 | 1,000 | 0,000 [−0,250; 0,250] |
| no_procede | 8 | 0,375 | 0,250 | 1 | 0 | 1,000 | −0,125 [−0,375; 0,000] |
| insuficiente | 20 | 0,600 | 0,600 | 3 | 3 | 1,000 | 0,000 [−0,250; 0,250] |
| estrato no_consta | 25 | 0,560 | 0,400 | 5 | 1 | 0,219 | −0,160 [−0,360; 0,000] |
| estrato no_reclame | 6 | 0,500 | 1,000 | 0 | 3 | 0,250 | 0,500 [0,167; 0,833] |
| estrato ya_reclame | 9 | 0,667 | 0,667 | 0 | 0 | 1,000 | 0,000 [0,000; 0,000] |

b = solo acierta `sin`; c = solo acierta `con`. Intervalo: bootstrap percentil, 10 000 remuestreos de casos, semilla 20261204 (los de subgrupo no están corregidos por comparaciones múltiples; n pequeño, potencia baja). Casos discordantes (9): S3-01, S3-04, S3-07, S3-24 solo acierta `con`; S3-02, S3-15, S3-17, S3-22, S3-32 solo acierta `sin` (tabla con valores en el fichero de comparación).

Motivos de abstención (mismas categorías que `docs/diagnostico-abstencion.md`), sin → con: reclamación previa no hecha 2 → 8; vía judicial 3 → 2; campos esenciales vacíos 1 → 1; detector de inyección 1 → 1; `evaluar` 0 relevantes 5 → 3; el modelo dice `insuficiente` 3 → 2; fallo de verificación de cita 1 → 1.

## Regla pre-registrada (aplicada sin reinterpretar)

Adoptar `con-prompt-a3` solo si mejora el dictamen con p < 0,10 y no aumenta los False espurios en «no consta». Mejora: no (b=5, c=4); p < 0,10: no (p=1,000); no aumenta False espurios: no (1 → 2). **Resultado: queda `variante-sin-prompt-a3`.**

## Límites

- n = 40 y una ejecución por variante; el LLM tiene variabilidad conocida entre ejecuciones (no se midió aquí).
- Etiquetas sintéticas, validadas solo por el consenso de dos etiquetadores (A Claude, B Gemini) y el arbitraje de Unai en 8 casos (κ dictamen A vs B 0,754); no hay revisión humana independiente del resto. A no leyó el BOE en detalle; las referencias son la unión de A y B.
- Clases desequilibradas (50 % `insuficiente`; `no_procede` = 8) y subclases muy pequeñas.
- test3 no se usó antes para decidir nada, pero los textos son sintéticos (autoría Gemini y Unai) y las fechas internas (finales de 2026) no coinciden con el reloj real (2026-12-04).
- El gold difiere de la especificación en 7 dictámenes (4 por consenso A=B y 3 por arbitraje; ver erratas) y en un `reclamado_previamente`.
- El digest de Ollama registrado es el de la medición; no consta el de las mediciones oficiales previas.

## Cómo reproducir

```powershell
# gold y hash (idempotente)
.\.venv\Scripts\python.exe scripts\generar_casos_test3.py --congelar
# una medición por variante: ver eval/results_test3/ENTORNO.md (worktree con el src de la etiqueta)
.\.venv\Scripts\python.exe eval\run_eval.py --config hibrida_rerank --split test3 --fecha 2026-12-04 --out-dir eval\results_test3\variante-sin-prompt-a3
# comparación pareada, regla incluida
.\.venv\Scripts\python.exe eval\diagnostico\comparar_test3.py --md eval\results_test3\comparacion_test3.md
.\.venv\Scripts\python.exe -m pytest ; .\.venv\Scripts\python.exe -m ruff check .
```
`run_eval --split test3` verifica el hash y se niega a repetir salvo `--forzar-remedicion` (queda como `_remedicionN`); `--limit` se rechaza.
