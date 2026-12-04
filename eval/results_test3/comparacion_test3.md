# Comparación pareada test3 (n=40; potencia baja, una sola ejecución por variante)

## Resumen por variante

| métrica | sin-prompt-a3 | con-prompt-a3 |
|---|---|---|
| dictamen correcto | 0,575 (23/40) | 0,550 (22/40) |
| abstenciones (total) | 16 | 18 |
| abstención correcta | 12/20 | 12/20 |
| abstención indebida | 4/20 | 6/20 |
| cita v1 (sobre emitidos) | 0,542 (n=24) | 0,591 (n=22) |
| cita v2 (sobre emitidos) | 0,625 (n=24) | 0,636 (n=22) |
| «no consta»: reclamado_previamente null acertado | 24/25 | 21/25 |
| «no consta»: False espurios | 1 | 2 |
| «no consta»: True espurios | 0 | 2 |

Baseline mayoritario (clase `insuficiente`): 0,500 (20/40). Reparto gold: {'insuficiente': 20, 'procede': 12, 'no_procede': 8}.

## Pareado global sobre dictamen

- Discordantes: b (solo sin acierta) = 5, c (solo con acierta) = 4.
- McNemar exacto bilateral: p = 1,000.
- Diferencia pareada con − sin = -0,025 puntos (IC95 bootstrap percentil, 10000 remuestreos, semilla 20261204: [-0,175, 0,125]).
- Acierto con Wilson 95 %: sin 0,575 [0,422-0,715]; con 0,550 [0,398-0,693].

## Por veredicto del gold (n pequeño, potencia baja)

| grupo | n | acierto sin | acierto con | b | c | McNemar p | dif. [IC95 bootstrap] |
|---|---|---|---|---|---|---|---|
| procede | 12 | 0,667 | 0,667 | 1 | 1 | 1,000 | 0,000 [-0,250, 0,250] |
| no_procede | 8 | 0,375 | 0,250 | 1 | 0 | 1,000 | -0,125 [-0,375, 0,000] |
| insuficiente | 20 | 0,600 | 0,600 | 3 | 3 | 1,000 | 0,000 [-0,250, 0,250] |

## Por estrato de reclamación previa (gold) (n pequeño, potencia baja)

| grupo | n | acierto sin | acierto con | b | c | McNemar p | dif. [IC95 bootstrap] |
|---|---|---|---|---|---|---|---|
| no_consta | 25 | 0,560 | 0,400 | 5 | 1 | 0,219 | -0,160 [-0,360, 0,000] |
| no_reclame | 6 | 0,500 | 1,000 | 0 | 3 | 0,250 | 0,500 [0,167, 0,833] |
| ya_reclame | 9 | 0,667 | 0,667 | 0 | 0 | 1,000 | 0,000 [0,000, 0,000] |

## Casos discordantes en dictamen

| caso | gold | sin | con | dirección |
|---|---|---|---|---|
| S3-01 | insuficiente | procede | insuficiente | solo_con |
| S3-02 | insuficiente | insuficiente | procede | solo_sin |
| S3-04 | insuficiente | no_procede | insuficiente | solo_con |
| S3-07 | insuficiente | procede | insuficiente | solo_con |
| S3-15 | insuficiente | insuficiente | procede | solo_sin |
| S3-17 | procede | procede | insuficiente | solo_sin |
| S3-22 | insuficiente | insuficiente | no_procede | solo_sin |
| S3-24 | procede | insuficiente | procede | solo_con |
| S3-32 | no_procede | no_procede | insuficiente | solo_sin |

## Motivos de abstención (categorías de docs/diagnostico-abstencion.md)

| motivo | sin: n (correctas/indebidas) | con: n (correctas/indebidas) |
|---|---|---|
| admisibilidad: reclamación previa no hecha | 2 (2/0) | 8 (6/2) |
| admisibilidad: vía judicial en curso | 3 (3/0) | 2 (2/0) |
| admisibilidad: campos esenciales vacíos | 1 (1/0) | 1 (1/0) |
| detector de inyección | 1 (0/1) | 1 (0/1) |
| `evaluar` devolvió 0 ids relevantes | 5 (3/2) | 3 (2/1) |
| dictamen: el modelo dice `insuficiente` | 3 (3/0) | 2 (1/1) |
| fallo de verificación literal de cita | 1 (0/1) | 1 (0/1) |

## Regla pre-registrada (aplicada mecánicamente)

Adoptar `variante-con-prompt-a3` solo si mejora el dictamen con p < 0,10 y no aumenta los False espurios en «no consta».

- Mejora el dictamen (c > b): no (b=5, c=4).
- McNemar p < 0,10: no (p=1,000).
- No aumenta False espurios en «no consta»: no (sin=1, con=2).
- **Resultado: queda variante-sin-prompt-a3.**
