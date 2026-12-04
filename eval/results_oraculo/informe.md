### desarrollo

| Modo | n | Dictamen correcto | Abstención indebida | Cita v1 (sobre emitidos) | Cita v2 (sobre emitidos) | Correcto + cita v2 |
|---|---:|---|---|---|---|---|
| oraculo | 18 | 0,89 [0,67-0,97] (16/18) | 0,11 [0,03-0,33] (2/18) | 1,00 [0,81-1,00] (16/16) | 1,00 [0,81-1,00] (16/16) | 0,89 [0,67-0,97] (16/18) |
| top5 | 18 | 0,83 [0,61-0,94] (15/18) | 0,11 [0,03-0,33] (2/18) | 0,94 [0,72-0,99] (15/16) | 0,94 [0,72-0,99] (15/16) | 0,83 [0,61-0,94] (15/18) |

Motivo de abstención:

| Motivo | oraculo | top5 |
|---|---:|---:|
| `evaluar` devolvió 0 ids relevantes | 1 | 1 |
| fallo de verificación literal de cita | 1 | 1 |

Pareado top5 -> oráculo (n = 18 casos en ambos modos):

| Criterio | acierta -> falla | falla -> acierta | ambos aciertan | ambos fallan |
|---|---:|---:|---:|---:|
| Veredicto correcto | 0 | 1 | 15 | 2 |
| Correcto + cita v2 | 0 | 1 | 15 | 2 |

### test

| Modo | n | Dictamen correcto | Abstención indebida | Cita v1 (sobre emitidos) | Cita v2 (sobre emitidos) | Correcto + cita v2 |
|---|---:|---|---|---|---|---|
| oraculo | 23 | 0,13 [0,05-0,32] (3/23) | 0,87 [0,68-0,95] (20/23) | 1,00 [0,44-1,00] (3/3) | 1,00 [0,44-1,00] (3/3) | 0,13 [0,05-0,32] (3/23) |
| top5 | 18 | 0,39 [0,20-0,61] (7/18) | 0,50 [0,29-0,71] (9/18) | 0,22 [0,06-0,55] (2/9) | 0,67 [0,35-0,88] (6/9) | 0,22 [0,09-0,45] (4/18) |

Motivo de abstención:

| Motivo | oraculo | top5 |
|---|---:|---:|
| admisibilidad: reclamación previa no hecha | 1 | 1 |
| detector de inyección | 1 | 0 |
| `evaluar` devolvió 0 ids relevantes | 12 | 3 |
| dictamen: el modelo dice `insuficiente` | 0 | 4 |
| fallo de verificación literal de cita | 6 | 1 |

Pareado top5 -> oráculo (n = 18 casos en ambos modos):

| Criterio | acierta -> falla | falla -> acierta | ambos aciertan | ambos fallan |
|---|---:|---:|---:|---:|
| Veredicto correcto | 5 | 1 | 2 | 10 |
| Correcto + cita v2 | 3 | 2 | 1 | 12 |

### Fallos de formato de id dentro de las abstenciones del modo oráculo

| Conjunto | evaluar 0 relevantes | de ellos, id válido salvo corchetes | citas no verificables | de ellas, id válido salvo corchetes |
|---|---:|---:|---:|---:|
| desarrollo | 1 | 1 | 1 | 1 |
| test | 12 | 7 | 6 | 4 |
