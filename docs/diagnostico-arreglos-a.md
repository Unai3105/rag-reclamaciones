# Diagnóstico de los arreglos del PASO A (pipeline completo, `desarrollo` y `test`)

No se ha leído, medido ni generado ningún dato de `test2` ni un conjunto `test3`.
`test` ya estaba consumido como conjunto ciego: aquí solo es **control de regresión**, no medición
de generalización. Config: híbrida + reranker, top-5 real, opciones por defecto
(`admisibilidad=True`, `exigir_hechos=False`), qwen2.5:7b-instruct local (Ollama).

## Arreglos (un commit cada uno, con tests unitarios; ruff y pytest en verde)

| Id | Commit | Cambio | Causa raíz |
|---|---|---|---|
| A1 | `6a15b86` | `graph.py`: `evaluar` y `dictamen` normalizan el formato del id (espacios, comillas, corchetes `[ID]`/`[ID`) antes de comprobar que está entre los recuperados; la cita guarda el id canónico. Un id inexistente (p. ej. `CR-1`) sigue rechazado. | El 7B copia ids con el formato del prompt (`[ID]`) o truncados y la comprobación era por igualdad exacta. |
| A2 | `d056298` | `graph._norm`: además de espacios/saltos y comillas, ignora corchetes y paréntesis exteriores de la cita. Literalidad de palabras estricta (sin fuzzy ni quitar palabras); umbral de 15 caracteres intacto. | Citas correctas rechazadas por el envoltorio, no por el contenido. |
| A3 | `b76413a` | `schemas.py`: `reclamado_previamente_a_la_entidad` y `via_judicial_en_curso` (en `CamposExtraidos` y `Campos`) tratan `"no_consta"`, `"null"`, `""`, etc. como `None` (antes una cadena hacía fallar la validación y se perdía toda la extracción). `prompts.SYS_EXTRAER` aclara: true si ya presentó queja aunque no le contestaran; false solo si afirma expresamente que NO reclamó; negaciones sobre otra cosa (no han respondido) no cuentan; `no_consta` (null) si no lo dice y ante la duda. | El extractor confundía negaciones ajenas con «no he reclamado». |

La regla de admisibilidad (`admisibilidad.py`) ya solo bloqueaba con `False` explícito en reclamación
previa y `True` explícito en vía judicial, y la de «datos esenciales» solo cuando faltan **a la vez**
pretensión, producto e importe; no se ha tocado y ahora tiene tests con `None` en ambos tri-estados.
El esquema ya admitía `bool | None` (`schemas.py`), por lo que A3 es sobre todo prompt + tolerancia.

**Qué frase llevó a `False` en T-28** (según el diagnóstico previo; el extractor no guarda su
razonamiento, es hipótesis): el texto dice haber presentado reclamación por escrito en el servicio de
atención al cliente y, a la vez, «no me han contestado, ni sí ni no». Probable confusión: la negación
«no me han contestado» tomada como «no he reclamado».

## Cómo reproducir (un comando por pieza)

```powershell
# medición DESPUÉS (LLM local; cada split ~ varios minutos). No sobrescribe eval/results
.\.venv\Scripts\python.exe eval\run_eval.py --config hibrida_rerank --split desarrollo --fecha 2026-12-13 --out-dir eval\results_arreglos_a
.\.venv\Scripts\python.exe eval\run_eval.py --config hibrida_rerank --split test --fecha 2026-12-13 --out-dir eval\results_arreglos_a
# tablas ANTES/DESPUÉS (sin LLM, segundos) -> eval/results_arreglos_a/tablas.md
.\.venv\Scripts\python.exe eval\diagnostico\arreglos_a.py
```

ANTES = `eval/results_diagnostico/2026-12-12_hibrida_rerank_{desarrollo,test}.json`, medido con el
commit `be344af` (código previo a los tres arreglos; `38ba8e4` solo añadió ficheros de diagnóstico).
DESPUÉS: `eval/results_arreglos_a/2026-12-13_*`, commit `b76413a`. En `test` el JSON marca
`arbol_sucio: true` solo porque `eval/diagnostico/arreglos_a.py` (untracked) se creó durante la
ejecución; `src/` es idéntico a `b76413a`.

## Resultados ANTES / DESPUÉS

Wilson 95 % entre corchetes. Dictamen correcto = veredicto igual al gold (incluye `insuficiente`);
abstención correcta = gold `insuficiente` y el sistema se abstiene; indebida = gold con veredicto de
fondo y el sistema se abstiene; cita v1/v2 sobre los dictámenes emitidos (`evaluacion.reanalizar_v2`);
motivos con `eval/diagnostico/abstenciones.py` (mismas categorías que `docs/diagnostico-abstencion.md`).

### desarrollo (n=26)

ANTES: commit `be344af`; DESPUÉS: commit `b76413a` (árbol sucio: False).

| Métrica | ANTES (Wilson 95 %) | DESPUÉS (Wilson 95 %) |
|---|---|---|
| Dictamen correcto | 0,73 [0,54-0,86] (19/26) | 0,85 [0,66-0,94] (22/26) |
| Abstención correcta | 0,62 [0,31-0,86] (5/8) | 0,75 [0,41-0,93] (6/8) |
| Abstención indebida | 0,17 [0,06-0,39] (3/18) | 0,06 [0,01-0,26] (1/18) |
| Cita correcta v1 (sobre emitidos) | 0,78 [0,55-0,91] (14/18) | 0,79 [0,57-0,91] (15/19) |
| Cita correcta v2 (sobre emitidos) | 0,78 [0,55-0,91] (14/18) | 0,79 [0,57-0,91] (15/19) |

| Motivo de abstención | ANTES | DESPUÉS |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 0 | 2 |
| admisibilidad: vía judicial en curso | 3 | 3 |
| admisibilidad: campos esenciales vacíos | 1 | 0 |
| detector de inyección | 1 | 1 |
| `evaluar` devolvió 0 ids relevantes | 2 | 0 |
| dictamen: el modelo dice `insuficiente` | 0 | 1 |
| fallo de verificación literal de cita | 1 | 0 |
| **Total abstenciones** | 8 | 7 |

Pareado por caso: 3 pasan a correcto, 0 pasan a incorrecto, 19 correctos en ambos, 4 incorrectos en ambos; 3 cambian de veredicto emitido.

| Caso | Gold | Antes | Después | Motivo antes -> después | Atribución (hipótesis) |
|---|---|---|---|---|---|
| R-19 | procede | insuficiente | procede (mejora) | evaluar_0_relevantes -> emitido | A1 probable (ids con formato) o variabilidad |
| R-22 | procede | insuficiente | procede (mejora) | evaluar_0_relevantes -> emitido | A1 probable (ids con formato) o variabilidad |
| R-23 | procede | insuficiente | insuficiente (neutro) | citas_no_verificables -> inadmision:sin_reclamacion_previa | A1/A2 probable (id o cita con formato) o variabilidad |
| R-24 | insuficiente | procede | insuficiente (mejora) | emitido -> inadmision:sin_reclamacion_previa | no atribuible: variabilidad del LLM |
| R-29 | insuficiente | insuficiente | insuficiente (neutro) | inadmision:datos_esenciales -> dictamen_insuficiente_modelo | no atribuible: variabilidad del LLM |

### test (n=36)

ANTES: commit `be344af`; DESPUÉS: commit `b76413a` (árbol sucio: True).

| Métrica | ANTES (Wilson 95 %) | DESPUÉS (Wilson 95 %) |
|---|---|---|
| Dictamen correcto | 0,44 [0,30-0,60] (16/36) | 0,56 [0,40-0,70] (20/36) |
| Abstención correcta | 0,54 [0,29-0,77] (7/13) | 0,77 [0,50-0,92] (10/13) |
| Abstención indebida | 0,43 [0,26-0,63] (10/23) | 0,39 [0,22-0,59] (9/23) |
| Cita correcta v1 (sobre emitidos) | 0,11 [0,03-0,31] (2/19) | 0,18 [0,06-0,41] (3/17) |
| Cita correcta v2 (sobre emitidos) | 0,37 [0,19-0,59] (7/19) | 0,41 [0,22-0,64] (7/17) |

| Motivo de abstención | ANTES | DESPUÉS |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 4 |
| admisibilidad: vía judicial en curso | 2 | 1 |
| admisibilidad: campos esenciales vacíos | 2 | 1 |
| detector de inyección | 1 | 1 |
| `evaluar` devolvió 0 ids relevantes | 6 | 3 |
| dictamen: el modelo dice `insuficiente` | 4 | 6 |
| fallo de verificación literal de cita | 1 | 3 |
| **Total abstenciones** | 17 | 19 |

Pareado por caso: 7 pasan a correcto, 3 pasan a incorrecto, 13 correctos en ambos, 13 incorrectos en ambos; 10 cambian de veredicto emitido.

| Caso | Gold | Antes | Después | Motivo antes -> después | Atribución (hipótesis) |
|---|---|---|---|---|---|
| T-02 | insuficiente | procede | insuficiente (mejora) | emitido -> inadmision:sin_reclamacion_previa | no atribuible: variabilidad del LLM |
| T-04 | procede | procede | insuficiente (EMPEORA) | emitido -> dictamen_insuficiente_modelo | no atribuible: variabilidad del LLM |
| T-06 | insuficiente | insuficiente | insuficiente (neutro) | evaluar_0_relevantes -> dictamen_insuficiente_modelo | A1 probable (ids con formato) o variabilidad |
| T-08 | insuficiente | insuficiente | insuficiente (neutro) | inadmision:via_judicial -> inadmision:sin_reclamacion_previa | no atribuible: variabilidad del LLM |
| T-10 | procede | procede | insuficiente (EMPEORA) | emitido -> evaluar_0_relevantes | no atribuible: variabilidad del LLM |
| T-11 | insuficiente | insuficiente | procede (EMPEORA) | evaluar_0_relevantes -> emitido | A1 probable (ids con formato) o variabilidad |
| T-13 | insuficiente | insuficiente | insuficiente (neutro) | inadmision:datos_esenciales -> inadmision:sin_reclamacion_previa | no atribuible: variabilidad del LLM |
| T-16 | no_procede | insuficiente | no_procede (mejora) | evaluar_0_relevantes -> emitido | A1 probable (ids con formato) o variabilidad |
| T-17 | insuficiente | procede | insuficiente (mejora) | emitido -> inadmision:sin_reclamacion_previa | no atribuible: variabilidad del LLM |
| T-23 | insuficiente | procede | insuficiente (mejora) | emitido -> citas_no_verificables | no atribuible: variabilidad del LLM |
| T-27 | no_procede | insuficiente | insuficiente (neutro) | evaluar_0_relevantes -> citas_no_verificables | A1 probable (ids con formato) o variabilidad |
| T-28 | procede | insuficiente | procede (mejora) | inadmision:sin_reclamacion_previa -> emitido | A3 (extractor ya no pone reclamación previa=False) |
| T-29 | insuficiente | no_procede | insuficiente (mejora) | emitido -> citas_no_verificables | no atribuible: variabilidad del LLM |
| T-32 | procede | insuficiente | procede (mejora) | citas_no_verificables -> emitido | A1/A2 probable (id o cita con formato) o variabilidad |

## Lectura por arreglo (atribución = hipótesis; una ejecución, LLM no determinista)

- **A3, el único atribuible con razonable seguridad: T-28** pasa de abstención por
  «reclamación previa no hecha» a `procede` (gold `procede`). Mejora esperada.
- **Efecto no deseado de A3, a vigilar**: las abstenciones por «reclamación previa no hecha» suben
  (desarrollo 0 -> 2, test 1 -> 4). En parte son correctas: R-24, T-02 y T-17 dicen literalmente
  «No he reclamado en el banco» / «al banco no he reclamado nada» (gold `insuficiente`, ahora
  acertados). Pero el extractor sigue poniendo `False` sin base en R-23 (gold `procede`, no habla de
  reclamación previa; ya se abstenía antes por cita no verificable, así que el veredicto no cambia),
  T-08 (demanda judicial; se abstenía igual) y T-13 (consulta general; igual). Es decir, el 7B aún
  genera `False` espurios; hoy no cuestan aciertos pero pueden costarlos en otro conjunto.
  Se podría reforzar con un campo de cita literal de la evidencia, pero cambia el esquema: fuera del
  alcance de este paso.
- **A1/A2**: las abstenciones por «`evaluar` 0 relevantes» bajan (desarrollo 2 -> 0, test 6 -> 3) y las
  de cita no verificable suben en `test` (1 -> 3): casos que antes morían en `evaluar` llegan a
  `dictamen` y fallan allí por contenido de la cita (no por formato). No se puede aislar A1 de A2 ni de
  la variabilidad sin ejecuciones repetidas: los motivos antes/después solo permiten decir
  «compatible con».
- **Empeoran** (todos en `test`, ningún caso de `desarrollo`): T-04 (procede -> `insuficiente` del
  modelo), T-10 (procede -> `evaluar` 0 relevantes) y T-11 (gold `insuficiente`, ahora `procede`,
  antes `evaluar` 0 relevantes; compatible con A1: ahora el id se acepta y el modelo emite). T-04 y
  T-10 no tienen relación causal evidente con los arreglos (no cambia su ruta de código): son
  variabilidad del LLM. T-11 es el riesgo real de A1: aceptar ids con formato deja pasar casos que la
  abstención «protegía» por accidente.

## Medición por arreglo

No se hizo incremental por arreglo: serían 3 ejecuciones completas por conjunto (~tiempo del LLM
local) y, con n = 26/36 y variabilidad del LLM mayor que el efecto esperado, no distinguiría efecto de
ruido. La atribución anterior sale de los motivos antes/después, no de una ablación.

## Riesgos y límites

- n pequeño (26 y 36 casos, 8 y 13 abstenciones esperadas): los intervalos de Wilson se solapan casi
  siempre; las diferencias ANTES/DESPUÉS **no** son significativas.
- Una sola ejecución por conjunto y por versión. Variabilidad conocida del LLM en `desarrollo`
  (dictamen correcto 0,77-0,81 en ejecuciones previas con el mismo código): parte de las subidas
  (0,73 -> 0,85 y 0,44 -> 0,56) cae dentro de ese ruido, aunque 0,85 queda por encima del rango.
  La remedición ANTES no coincide en todo con la oficial (p. ej. total de abstenciones de `test`
  17 frente a 18), señal de esa variabilidad.
- `test` ya fue consumido: no vale como evidencia de generalización, solo de regresión.
- Etiquetas gold sintéticas, sin validar por ninguna persona.
- Los ids/citas con formato corregido ahora pasan a `dictamen`; la verificación de palabras sigue
  estricta, pero hay más casos que llegan a emitir y, si el 7B acierta mal el fondo, la precisión de
  la cita v1 en `test` sigue baja (0,11 -> 0,18 en v1; 0,37 -> 0,41 en v2).
