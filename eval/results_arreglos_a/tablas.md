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
| R-23 | procede | insuficiente | insuficiente (neutro) | citas_no_verificables -> inadmision:sin_reclamacion_previa | A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar) |
| R-24 | insuficiente | procede | insuficiente (mejora) | emitido -> inadmision:sin_reclamacion_previa | A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar) |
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
| T-02 | insuficiente | procede | insuficiente (mejora) | emitido -> inadmision:sin_reclamacion_previa | A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar) |
| T-04 | procede | procede | insuficiente (EMPEORA) | emitido -> dictamen_insuficiente_modelo | no atribuible: variabilidad del LLM |
| T-06 | insuficiente | insuficiente | insuficiente (neutro) | evaluar_0_relevantes -> dictamen_insuficiente_modelo | A1 probable (ids con formato) o variabilidad |
| T-08 | insuficiente | insuficiente | insuficiente (neutro) | inadmision:via_judicial -> inadmision:sin_reclamacion_previa | A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar) |
| T-10 | procede | procede | insuficiente (EMPEORA) | emitido -> evaluar_0_relevantes | no atribuible: variabilidad del LLM |
| T-11 | insuficiente | insuficiente | procede (EMPEORA) | evaluar_0_relevantes -> emitido | A1 probable (ids con formato) o variabilidad |
| T-13 | insuficiente | insuficiente | insuficiente (neutro) | inadmision:datos_esenciales -> inadmision:sin_reclamacion_previa | A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar) |
| T-16 | no_procede | insuficiente | no_procede (mejora) | evaluar_0_relevantes -> emitido | A1 probable (ids con formato) o variabilidad |
| T-17 | insuficiente | procede | insuficiente (mejora) | emitido -> inadmision:sin_reclamacion_previa | A3-prompt (extractor: el nuevo SYS_EXTRAER pone False; efecto directo, no azar) |
| T-23 | insuficiente | procede | insuficiente (mejora) | emitido -> citas_no_verificables | no atribuible: variabilidad del LLM |
| T-27 | no_procede | insuficiente | insuficiente (neutro) | evaluar_0_relevantes -> citas_no_verificables | A1 probable (ids con formato) o variabilidad |
| T-28 | procede | insuficiente | procede (mejora) | inadmision:sin_reclamacion_previa -> emitido | A3 (extractor ya no pone reclamación previa=False) |
| T-29 | insuficiente | no_procede | insuficiente (mejora) | emitido -> citas_no_verificables | no atribuible: variabilidad del LLM |
| T-32 | procede | insuficiente | procede (mejora) | citas_no_verificables -> emitido | A1/A2 probable (id o cita con formato) o variabilidad |
