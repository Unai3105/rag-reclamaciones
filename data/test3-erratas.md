# test3: erratas de la especificación y diferencias con el gold

Hecho = lo que dicen los ficheros; hipótesis = interpretación marcada. La especificación
(`data/test3-especificacion.jsonl`) fijó el diseño de cada caso antes de escribir el texto; el
gold final es el **consenso de dos etiquetadores ciegos (A Claude, B Gemini)** o, donde difieren,
el **arbitraje de Unai** (`data/test3-etiquetas/arbitraje.jsonl`, 8 casos). Donde el gold difiere
de la especificación, **manda el gold**; la especificación no se usa para puntuar. Los campos
previstos de la especificación no están en `data/casos_test3.jsonl`.

## A. Consenso A=B distinto de la especificación (5 casos)

| caso | campo | especificación | gold (A=B) | motivo |
|---|---|---|---|---|
| S3-02 | reclamado_previamente | true | null (no consta) | El texto se contradice sobre si hubo comunicación con el banco (dice que reclamó y luego que nunca habló con él); A y B etiquetan «no consta». El dictamen (insuficiente) coincide. |
| S3-05 | dictamen | no_procede | insuficiente | El cliente solo pide sancionar al banco y no aporta un hecho evaluable con criterio (A) ni datos sobre la cuota de seguro (B). |
| S3-19 | dictamen | procede | insuficiente | Los textos de Unai no dicen si la deuda garantizada por el aval se extinguió ni qué gestiones hubo; faltan datos esenciales (A y B). |
| S3-23 | dictamen | no_procede | insuficiente | Cargo de 210 EUR sin entidad ni concepto identificados y sin constar el plazo desde la reclamación; faltan datos esenciales (A y B). |
| S3-33 | dictamen | no_procede | insuficiente | El cliente alega coacción verbal que contradice el contrato (seguro opcional); la prueba excede los criterios disponibles (A y B). |

Hipótesis (no verificada): en S3-19 y S3-23 el texto final de Unai quitó datos que la
especificación daba por supuestos, por lo que el veredicto previsto dejó de ser derivable.

## B. Arbitraje de Unai distinto de la especificación (3 casos, informativo)

| caso | campo | especificación | gold (arbitraje) |
|---|---|---|---|
| S3-20 | dictamen | no_procede | procede |
| S3-21 | dictamen | procede | insuficiente |
| S3-22 | dictamen | no_procede | insuficiente |

## C. Consecuencia

Dictamen: el gold coincide con la especificación en 33 de 40 casos (difieren los 4 de la tabla A
con campo dictamen: S3-05, S3-19, S3-23 y S3-33, más S3-20, S3-21 y S3-22 de la tabla B). Reclamado previamente: difiere solo S3-02. Vía judicial: sin diferencias.
Reparto final y desequilibrio de clases: `docs/test3-resultados.md`.
