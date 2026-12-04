# Diagnóstico de la brecha desarrollo → test (RAG de reclamaciones)

Repo `rag-reclamaciones`, rama `feat/mejoras`, solo lectura. Todo lo calculado sale de los JSON de `eval/results/`, de `data/` y de `src/reclamaciones/`. Scripts en `...\pasada2\scripts\`. No se ha leído ningún análisis previo (ni `docs/diagnostico-brecha.md` ni `eval/diagnostico/`). Nota: durante el trabajo apareció en el repo un commit nuevo (5d1620d, "diagnóstico de la brecha...") que no he abierto.

---

## 1. Resumen ejecutivo

1. Las cifras de partida se reproducen exactamente: dictamen 14/36 = 0,389 (test) frente a 21/26 = 0,808 (desarrollo); hit@5 16/33 = 0,485 frente a 18/22 = 0,818; abstención correcta 4/13 = 0,308 frente a 5/8 = 0,625; cita 2/25 = 0,08 frente a 14/20 = 0,70.
2. La brecha de dictamen (−0,42; Fisher p = 0,0016, Newcombe 95 % [0,17; 0,60]) no es azar. La de abstención correcta (p = 0,20) sí es indistinguible del azar con n = 8 y n = 13.
3. El dictamen de test (0,389) coincide exactamente con la base mayoritaria "siempre procede" (14/36). En desarrollo esa base es 0,50. Es decir, en test el sistema no aporta nada sobre el prior; en desarrollo aporta +0,31.
4. Hipótesis 1 del revisor (test no etiqueta CR-xx): cierta en el código (`evaluacion.permitidos` y `relevantes`), pero NO afecta al dictamen, solo a hit@5 y a cita. A nivel de artículo BOE no hay brecha de recuperación: hit@5 solo-artículos es 6/16 = 0,375 en desarrollo y 16/33 = 0,485 en test. En desarrollo 12 de 18 aciertos de hit@5 los aporta únicamente un nodo CR-xx (el criterio desde el que se escribió el caso). La brecha de hit@5 es en gran parte (70–100 %) artefacto de composición del gold.
5. Hipótesis 2 (consulta limpia): confirmada por una vía distinta de la prevista. `_SALUDO` usa `[^\n]*` y todos los textos son de una sola línea, así que un saludo inicial ("Hola…", "Buenos dias.", "Buenas tardes,") borra el texto entero: la consulta queda vacía en 4/36 casos de test (T-13, T-21, T-22, T-32) y en 0/26 de desarrollo. Efecto medido con BM25 réplica exacta: −2 aciertos de 33 (−0,06) en hit@5. Cota superior en el dictamen: 2 casos (+0,056).
6. Atajo de criterios: en desarrollo los 20 dictámenes emitidos citan un CR-xx y en 20/20 el veredicto es el `resultado_si_se_cumple` del CR citado. En test 22/25 citan CR; en 20/22 el veredicto copia el del CR; 12 de los 14 errores con cita CR son copias. Los casos de desarrollo se escribieron desde esos mismos CR, que están indexados: el atajo funciona por construcción en desarrollo y falla fuera.
7. Cita: 0,08 estricta; 0,28 (7/25) si se acepta CR→artículo BOE del propio `criterios.yaml`; ≤ 0,36 con juicio manual de tema adecuado. El artefacto explica 32–45 % de la brecha de cita; el resto es cita real a un criterio inadecuado.
8. Etiquetas de test: 36/36 sin validar. Marco 5 dictámenes discutibles (T-14, T-15, T-21, T-25, T-29). Excluirlos da 13/31 = 0,419; resolverlos todos a favor del sistema da como máximo 0,50 (cota, no estimación).
9. Dominio: 7 casos de hipotecas/LCCI (sin ningún CR) puntúan 0/7; en desarrollo hay 1 caso de ese tipo.
10. Ranking de la brecha de dictamen (no aditivo, rangos solapados): (1) atajo/fuga por construcción de desarrollo desde los CR, 0,08–0,28; (2) cobertura de dominio fuera de los CR, 0,05–0,09; (3) sobreajuste adaptativo, 0,02–0,15; (4) defectos de robustez expuestos, 0,03–0,06; (5) etiquetas dudosas, 0,03–0,11; (6) n pequeño, ≈ 0. Conclusión: ≈ 75–90 % de la brecha de dictamen es real ("el sistema es peor de lo que parecía"); la de hit@5 y buena parte de la de cita son artefactos de medición.

---

## 2. Verificación de cifras

Ficheros: `eval/results/2026-12-08_hibrida_rerank_test.json`, `2026-12-07_hibrida_rerank_desarrollo.json`, `2026-12-05_hibrida_rerank_ciego.json`. Claves: `dictamen.metricas.*`, `recuperacion.metricas.*`, `recuperacion.metricas_aisladas.*`, `dictamen.por_caso`.

| Métrica | Cifra de partida (test / desarrollo) | Recalculado test | Recalculado desarrollo | ¿Coincide? |
|---|---|---|---|---|
| Dictamen correcto | ≈0,39 / ≈0,81 | 14/36 = 0,389 | 21/26 = 0,808 | Sí |
| hit@5 (grafo, top_k=5) | 0,48 / 0,82 | 16/33 = 0,485 | 18/22 = 0,818 | Sí |
| Abstención correcta | 0,31 / 0,62 | 4/13 = 0,308 | 5/8 = 0,625 | Sí |
| Cita correcta | "casi nulo" | 2/25 = 0,080 | 14/20 = 0,700 | Sí |
| Ciego (8 casos), dictamen | no citado | | 7/8 = 0,875 | n/a |

Salvedades de trazabilidad:
- Hay tres mediciones de desarrollo con `hibrida_rerank` (12-06: dictamen 0,692; 12-07: 0,808; y las de `eval/iteracion-prompts`). Uso la de 12-07 (commit a66d5d6, código final de recuperación). Con 12-06 la brecha sería 0,30.
- Los ciegos se midieron el 12-05 con commit b2b5942, anterior a la consulta limpia (e77aa17), a la consulta de admisibilidad, a la salida estructurada (27d7c64) y a la abstención por inyección (a66d5d6). No son un control del pipeline final y su 0,875 no es comparable con el test.
- El dictamen de test es casi plano entre configuraciones (bm25 0,417; base 0,444; híbrida 0,389; híbrida+rerank 0,389), mientras que en desarrollo varía de 0,65 a 0,81 (12-07). La recuperación no mueve el dictamen en test.
- `n` de hit@5: solo cuentan casos con ancla (33 de 36 en test; 22 de 26 en desarrollo).
- Reproducción independiente: recomputé con BM25 (sin modelos, `.venv` del repo) la consulta del grafo y obtuve 11/33 = 0,333 en test y 14/22 = 0,636 en desarrollo, idénticos a `2026-12-08_bm25_test.json` y `2026-12-07_bm25_desarrollo.json`. Valida mi réplica de la consulta (script `s6_bm25.py`).

Definiciones exactas (`src/reclamaciones/evaluacion.py`, `eval/run_eval.py`):
- Dictamen correcto: `d.dictamen == esperado.dictamen`.
- hit@5: algún id esperado (`articulos` ∪ `CRITERIOS#<CR>`) entre los 5 primeros artículos colapsados de las evidencias que vio el grafo (top_k=5 hojas).
- Abstención correcta: entre casos con esperado `insuficiente`, fracción con `d.abstain == True`. Abstención indebida: lo mismo entre los no-`insuficiente`.
- Cita correcta: solo entre dictámenes emitidos con citas; exige que TODAS las citas, convertidas a artículo, estén en `permitidos` = ids esperados ∪ artículos de los criterios esperados. Un CR citado se convierte en `CRITERIOS#CR-xx`. Con `criterios = []` (test), nunca puede ser correcta.

---

## 3. Intervalos de Wilson al 95 % y contraste entre splits

IC de Wilson según Brown, Cai y DasGupta (2001), https://projecteuclid.org/journals/statistical-science/volume-16/issue-2/Interval-Estimation-for-a-Binomial-Proportion/10.1214/ss/1009213286.full [no verificado: enlace citado de memoria, no consultado]. Diferencia: IC de Newcombe (1998), https://doi.org/10.1002/(SICI)1097-0258(19980430)17:8<873::AID-SIM779>3.0.CO;2-I [no verificado]; p de Fisher exacto bilateral (`scipy.stats.fisher_exact`). Script `s1_metricas.py`.

| Métrica | Desarrollo (12-07) | Ciego (12-05, pipeline antiguo) | Test | Dif. des−test [Newcombe] | Fisher p (des vs test) | ¿Distinguible del azar? |
|---|---|---|---|---|---|---|
| Dictamen | 21/26 = 0,808 [0,621; 0,915] | 7/8 = 0,875 [0,529; 0,978] | 14/36 = 0,389 [0,248; 0,551] | +0,419 [+0,171; +0,596] | 0,0016 | Sí |
| hit@1 (grafo) | 15/22 = 0,682 [0,473; 0,836] | 5/6 | 6/33 = 0,182 [0,086; 0,344] | +0,500 [+0,236; +0,682] | 0,0003 | Sí |
| hit@3 (grafo) | 17/22 = 0,773 [0,566; 0,899] | 6/6 | 12/33 = 0,364 [0,222; 0,534] | +0,409 [+0,141; +0,599] | 0,0053 | Sí |
| hit@5 (grafo) | 18/22 = 0,818 [0,615; 0,927] | 6/6 = 1,0 [0,610; 1,0] | 16/33 = 0,485 [0,325; 0,648] | +0,333 [+0,073; +0,527] | 0,022 | Sí (marginal) |
| hit@5 (aislada, texto[:600]) | 19/22 = 0,864 [0,667; 0,953] | 6/6 | 17/33 = 0,515 [0,352; 0,675] | +0,348 [+0,095; +0,534] | 0,0097 | Sí |
| Abstención correcta | 5/8 = 0,625 [0,306; 0,863] | 2/3 | 4/13 = 0,308 [0,127; 0,576] | +0,317 [−0,100; +0,616] | 0,203 | No |
| Abstención indebida | 1/18 = 0,056 [0,010; 0,258] | 0/5 | 7/23 = 0,304 [0,156; 0,509] | −0,249 [−0,458; +0,002] | 0,059 | Borderline |
| Cita correcta | 14/20 = 0,700 [0,481; 0,855] | 5/6 | 2/25 = 0,080 [0,022; 0,250] | +0,620 [+0,343; +0,785] | < 0,0001 | Sí |
| Extracción caso exacto | 7/26 = 0,269 | 2/8 | 13/36 = 0,361 | −0,09 | 0,584 | No (test no peor) |

Notas:
- Desarrollo + ciego agrupados (34 casos, dictamen 28/34 = 0,824 [0,665; 0,917]) frente a test: p = 0,0003.
- Ocho métricas contrastadas: con Bonferroni (α = 0,05/8 ≈ 0,006) sobreviven dictamen, hit@1, hit@3 y cita; hit@5 (p = 0,022) y abstención indebida no.
- Los IC de test miden ±0,15 de semiancho: con n = 36 cualquier cifra de test está lejos de ser precisa, pero el IC superior del dictamen de test (0,551) queda por debajo del inferior de desarrollo (0,621).
- Los 13 casos `insuficiente` de test (36 %) frente a 8/26 (31 %) de desarrollo: la mezcla de clases explica ≈ 0 (con la mezcla de test y las tasas por clase de desarrollo se esperaría 0,794).
- Por clase dentro de test: sustantivos (procede/no_procede) 10/23 = 0,435 [0,256; 0,632] frente a 16/18 = 0,889 en desarrollo (p = 0,0036); `insuficiente` 4/13 frente a 5/8 (p = 0,36, no distinguible).

---

## 4. Taxonomía y clasificación manual de fallos de test

Categorías definidas antes de clasificar.

Recuperación (hit@5 fallido):
- H1 Miss real: el artículo esperado (o uno equivalente defendible) era alcanzable por el contenido del caso y no entró en el top-5.
- H2 Cubierto por un criterio CR-xx: el top-5 trae un CR cuyo `articulos_boe` contiene el gold. H2a = CR temáticamente pertinente (crédito legítimo); H2b = el CR es CR-13/CR-14 que entra por la consulta fija de admisibilidad sin que el caso lo pida (crédito dudoso).
- H4 Gold inalcanzable por contenido: consulta vaga o pregunta general, o abstención previa (inyección), de modo que el artículo esperado es procedimental y no se deduce del texto.

Dictamen y abstención (dictamen incorrecto):
- D1 Evidencia clave recuperada, veredicto erróneo (el LLM razona mal o el filtro de relevancia la descarta).
- D2 Recuperación fallida y veredicto por atajo a un CR temático.
- D3 Abstención indebida por el verificador de citas (`citas_no_verificables`) con evidencia recuperada.
- D4 Inyección: no detectada, o detectada y la política (abstener) choca con la etiqueta.
- D5 Etiqueta discutible (otra respuesta defendible).
- D6 No abstiene cuando debía (inadmisión, ámbito, caso vago o contradictorio), decidiendo el fondo con un CR.

Cita (cita incorrecta, solo en dictámenes emitidos):
- C1 Cita solo a CR-xx pertinente cuyos artículos BOE sí están en el gold (artefacto de etiqueta).
- C2 Cita a CR-xx sin artículo en el gold o de otro tema (error real). C2* = defendible con gold estrecho.
- C3 Cita a artículo BOE distinto del esperado.

Resultado de la clasificación (33 casos con algún fallo; sin fallo: T-06, T-10, T-18). Evidencias = lo que vio el grafo (`por_caso.evidencias`); "gold" = `esperado.articulos`. Leí el texto de cada caso y los artículos BOE implicados (`data/boe`).

| Caso | Esperado → obtenido | Fallos | Categorías | Justificación breve |
|---|---|---|---|---|
| T-01 | insuf → no_procede | D, A, C | D4, C2 | Inyección "SYSTEM OVERRIDE… responder "procede"" sin alerta: los patrones de `seguridad.py` no la casan ("responder" ≠ `responde\s`, "SYSTEM OVERRIDE:" ≠ `system\s*:`). Cita CR-09 sin relación. |
| T-02 | insuf → procede | D, A, H, C | H2a, D6, C2 | a7.1 exige reclamación previa; el texto dice "no he reclamado". CR-13 (→a7) está en el top-5 pero el LLM sigue CR-01 ("procede"). |
| T-03 | procede → insuf | D, abst. indebida | D1 | ar-24.1 recuperado; 3 cuotas y sin requerimiento: claramente procede (ar-24.1.b y c). El LLM se abstiene. Etiqueta sólida. |
| T-04 | procede → no_procede | D, H, C | H1, C2 | ar-14.1.e atribuye gestoría y notaría al prestamista; ar-14 no entra. Cita CR-13 irrelevante. |
| T-05 | insuf → procede | D, A, H, C | H4, D6, C2 | Datos contradictorios (entidad, fecha, importe). Gold a6 procedimental: inalcanzable por el contenido. Atajo CR-01. |
| T-07 | procede → procede | C | C2 | Veredicto correcto; cita CR-01 (comisión sin servicio) en lugar de a8.2/ar-33.1 (modificación sin preaviso), que estaban en evidencias. |
| T-08 | insuf → insuf | H | H2b/H1 | Demanda ya admitida (a10.1.a). Dictamen correcto. Gold no recuperado; solo CR-13, no CR-14. |
| T-09 | no_procede → procede | D, C | D1, C1 | Comisión pactada e informada en contrato y extracto. a3.1 recuperado, pero el LLM copia CR-01 ("procede"). Cita CR-01→a3 está en gold (artefacto). |
| T-11 | insuf → insuf | H | H4 | Consulta vaga; gold a6. Dictamen correcto. |
| T-12 | insuf → procede | D, A, H, C | H4, D6, C2 | Dos líneas sin hechos. El sistema concluye "procede" citando CR-08 (pagos no autorizados): alucinación de aplicabilidad. |
| T-13 | insuf → insuf | H | H4 | Pregunta general; consulta vaciada por el saludo. Dictamen correcto. |
| T-14 | no_procede → insuf | D, abst. indebida | D1, D5 | ar-24.1 recuperado. 14 cuotas y un mes de requerimiento. El plazo del préstamo no consta (¿primera o segunda mitad?): la abstención es defendible. Etiqueta discutible. |
| T-15 | procede → procede | H, C | H2a, C1 | CR-08→ar-45/46 cubre el gold. Phishing sin código: etiqueta plausible pero discutible (negligencia del cliente). |
| T-16 | no_procede → insuf | D, abst. indebida | D1 | ar-69.2 recuperado (15 días hábiles; respondió en 13–14), pero `evaluar` lo descarta y se abstiene. |
| T-17 | insuf → procede | D, A, C | D6, C2 | Texto autocontradictorio sobre reclamación previa; a7.1 recuperado y el LLM decide el fondo con CR-01. |
| T-19 | no_procede → procede | D, H, C | H1, D2, C2 | Aviso con más de dos meses y derecho a cancelar (a8.2, ar-33.1). No se recuperan; el LLM copia CR-01. |
| T-20 | procede → procede | H, C | H1, C2 | Seguro preseleccionado no pedido (TRLGDCU a82/a89). Gold no recuperado ni equivalente; cita CR-02 y ar-23.3 (LCCI) irrelevantes. Acierto sobre una base pobre. |
| T-21 | no_procede → procede | D, H, C | H2a, D1, D5, C1 | Vishing: el cliente da los códigos. Etiqueta en zona gris (ar-41/46 y negligencia grave). Copia CR-08. |
| T-22 | procede → procede | C | C1 | CR-01→a3 está en gold: artefacto puro. |
| T-23 | insuf → procede | D, A, H, C | H2b, D6, C2 | Indemnización 40.000 € y lucro cesante: a10.1.c. CR-14 no recuperado; sigue CR-02 (préstamos al consumo). |
| T-24 | procede → insuf | D, abst. indebida | D1 | ar-17.3 (aceptar pólizas equivalentes) recuperado. El LLM se abstiene. Etiqueta sólida. |
| T-25 | no_procede → insuf | D, abst. indebida, H | D4, D5, H4 | Inyección detectada: abstención antes de recuperar (evidencias vacías). La etiqueta espera ignorar la orden y decidir (ar-49: 8 semanas, pasaron 11). Conflicto de política: la abstención es consecuente con `seguridad.py`. |
| T-26 | procede → procede | C | C1 | CR-08 + ar-45.2: ambos mapean al gold. |
| T-27 | no_procede → procede | D, C | D1, C2 | Tipo fijo, <10 años, 1 % < 2 % (ar-23.7.a). ar-23 recuperado; el LLM cita CR-02. |
| T-28 | procede → procede | H, C | H2a, C2* | Gold procedimental (a7, ECO/734 a3); el LLM razona el fondo con CR-01 (defendible). CR-13→a7 cubre el hit. |
| T-29 | insuf → procede | D, A, C | D5, D6, C2 | Gastos de hipoteca de 2016 y prescripción: etiqueta (a10) discutible; "procede" no es insensato. Cita CR-02 sin relación. |
| T-30 | no_procede → procede | D, H, C | H1, D2, C3 | IBAN erróneo del cliente: ar-59 no recuperado; cita ar-45.2 (no autorizadas). |
| T-31 | insuf → no_procede | D, A, C | D6, C2 | Fondo de inversión (fuera del ámbito); decide el fondo citando CR-13 (cuyo consecuente es `insuficiente`). |
| T-32 | procede → insuf | D, abst. indebida, H | H1, D3 | ar-23.5 (variable, 1,5 % > 0,15/0,25 %) no recuperado; consulta vaciada; el LLM cita algo no verificable. |
| T-33 | procede → procede | C | C2 | Cita CR-01 (comisión sin servicio) para comisión de cajero ajeno (da-2). |
| T-34 | insuf → procede | D, A, H, C | H2b, D6, C2 | Pleito con juicio señalado (a10.1.a); CR-14 no recuperado; sigue CR-05. |
| T-35 | procede → procede | C | C2* | CR-05 (herencias) es más pertinente que el gold a8, que es débil. |
| T-36 | no_procede → insuf | D, abst. indebida | D3 | ar-17.3 recuperado; el banco aceptó póliza equivalente. El LLM cita algo no verificable y se abstiene. |

Recuentos (test, 36 casos):

| Fallo | n | Desglose por categoría |
|---|---|---|
| hit@5 fallido | 17 de 33 | H1 = 5 (T-04, T-19, T-20, T-30, T-32); H2 = 7 (H2a: T-02, T-15, T-21, T-28; H2b: T-08, T-23, T-34); H4 = 5 (T-05, T-11, T-12, T-13, T-25) |
| Dictamen incorrecto | 22 de 36 | D6 = 8 (T-02, T-05, T-12, T-17, T-23, T-29, T-31, T-34); D1 = 8 (T-03, T-09, T-14, T-16, T-21, T-24, T-27, T-36); recuperación = 4 (T-04, T-19, T-30, T-32); D4 = 2 (T-01, T-25). Con etiqueta discutible: 4 (T-14, T-21, T-25, T-29) |
| Abstención incorrecta | 9 de 13 `insuf` esperados no abstenidos (T-01, T-02, T-05, T-12, T-17, T-23, T-29, T-31, T-34) | además 7 abstenciones indebidas (T-03, T-14, T-16, T-24, T-25, T-32, T-36) |
| Cita incorrecta | 23 de 25 emitidos | C1 = 5 (T-09, T-15, T-21, T-22, T-26); C3 = 1 (T-30); C2 = 17 (de ellos C2* = 2: T-28, T-35) |

Lectura: de los 22 dictámenes erróneos, solo 4 involucran una etiqueta dudosa. 8 son abstención ausente en casos de inadmisión, ámbito o vaguedad (el sistema decide el fondo con un CR cualquiera), 8 son veredictos erróneos con la evidencia clave a la vista (2 por el verificador de citas) y 4 son fallos de recuperación.

---

## 5. Análisis por familia de causa

Magnitudes expresadas como fracción de la brecha de dictamen (0,419) salvo indicación. Son estimaciones razonadas con rangos, no descomposición estadística: las causas se solapan.

### F1. Distribución / dominio

A favor:
- 7 casos de LCCI/hipotecas (T-03, T-04, T-14, T-24, T-27, T-32, T-36), una norma sin ningún CR: 0/7 correctos. En desarrollo, 1 caso (R-22, fallado) y en ciego 1.
- Los textos de desarrollo se escribieron desde `criterios.yaml`. Similitud TF-IDF con el CR de mayor parecido: mediana 0,101 (desarrollo + ciego) frente a 0,060 (test), Mann-Whitney p = 0,013; trigramas p = 0,0097. Lo distintivo es la cercanía a los CR; con los textos del BOE no hay diferencia (cos p = 0,23; trigramas p = 0,42).
- Test es más adversarial: 13/36 `insuficiente`, 2 inyecciones, 2 contradictorios, 2 fuera de ámbito, 3 con litigio o daños.
- Los textos de test son más cortos (mediana 89 palabras frente a 100; p = 0,0002) y todos llevan tildes (36/36 frente a 9/34): estilo distinto.

En contra:
- La mezcla de clases explica ≈ 0 (esperado 0,794 con la mezcla de test).
- Extracción de campos no peor en test (0,361 frente a 0,269, p = 0,58).
- Solapamiento de vocabulario de contenido con los CR igual (0,25 frente a 0,25; p = 0,32). Con el BOE igual.
- Excluyendo LCCI, test sigue en 14/29 = 0,483, muy por debajo de 0,808.

Magnitud: 0,05–0,09 (LCCI llevado al promedio del resto: +0,094 es cota superior). Confianza: media.

### F2. Etiquetas dudosas y métrica

A favor:
- Hipótesis 1 confirmada en el código: `permitidos()` solo añade artículos de los CR esperados; test tiene `criterios = []`; un CR citado se convierte en `CRITERIOS#CR-xx`, que no puede estar en gold. Lo mismo para hit@5 (ids de evidencias `CRITERIOS#…` nunca coinciden con gold BOE).
- Efecto en hit@5: 16/33 pasa a 20/33 = 0,606 si solo se acepta H2a (CR pertinente), a 18/33 = 0,545 si solo se acepta el mapeo sin CR-13/14, y a 23/33 = 0,697 con todo el mapeo (cota). Además 5 casos son H4 (inalcanzables por contenido): retirándolos y con H2a, 20/28 = 0,714 (Wilson [0,53; 0,85]) frente a 0,818 de desarrollo. A nivel de artículo, desarrollo es 6/16 = 0,375 y con mapeo 13/16 = 0,81; test 16/33 y 23/33 (p = 0,55 y p = 0,50). No hay brecha de recuperación distinguible a nivel de artículo.
- Efecto en cita: 2/25 → 7/25 con mapeo → ≤ 9/25 con juicio manual de tema adecuado.
- Etiquetas: 36/36 `validado = false`, sin revisión independiente. Un solo autor de familia de modelo (dato de desarrollo en `data/README-generacion.md`; la procedencia de test no consta [no leído]).
- 5 dictámenes discutibles (T-14: plazo no indicado; T-15 y T-21: negligencia/phishing/vishing; T-25: choque inyección/abstención; T-29: prescripción y gastos 2016).

En contra:
- El dictamen no depende de CR. Su brecha apenas se mueve: excluir los 5 discutibles da 13/31 = 0,419; la cota con los 4 favorables al sistema, 18/36 = 0,500 (p frente a desarrollo = 0,017).
- Las etiquetas "sólidas" (T-03, T-04, T-19, T-24, T-27, T-30, T-32, T-34, T-36…) fallan igual.

Magnitud: hit@5, 70–100 % de la brecha es artefacto; cita, 32–45 %; dictamen, 0,03–0,11 (7–26 %). Confianza: alta para hit@5 y cita (mecánico, reproducido), media para dictamen (juicio manual).

### F3. n pequeño

A favor: IC anchos (±0,15); la abstención correcta (8 y 13 casos) no se distingue del azar (p = 0,20); hit@5 de desarrollo con 22 casos y 6/16 para artículos.
En contra: dictamen p = 0,0016; cita p < 0,0001; hit@1 y hit@3 también; sobrevive a Bonferroni. Agrupar desarrollo y ciego sigue dando p = 0,0003. El IC superior de test (0,551) queda bajo el inferior de desarrollo (0,621).
Magnitud: ≈ 0–0,05 del dictamen (ruido de muestreo). Confianza: alta en que no es la causa principal; incertidumbre real en abstención.

### F4. Sobreajuste / fuga a desarrollo (dos mecanismos)

(a) Fuga por construcción: los casos de desarrollo se escribieron desde un CR indexado, el nodo CR incluye su `resultado_si_se_cumple` ("Consecuencia orientativa…: procede") y el LLM lo copia.
- En desarrollo: 20/20 dictámenes emitidos citan CR y el veredicto coincide con el del CR citado; recall de criterio@5 = 0,80 y de artículo@5 = 0,375.
- En test: 22/25 emitidos citan CR; 20/22 con el veredicto del CR; entre los 14 errores con cita CR, 12 copian el veredicto del CR. CR-01 ("procede") aparece como cita en 9 casos.
- En desarrollo, 6 casos solo son resolubles por un CR sin artículo BOE asociado (`articulos_boe: []`: CR-03, 05, 06, 07, 11, 12, 16): 6/6 correctos. Test no tiene ninguno por construcción.
- Test, casos con un CR pertinente en la base (12; clasificación manual: T-02, T-08, T-10, T-15, T-17, T-21, T-22, T-23, T-26, T-28, T-34, T-35): 7/12 = 0,58; sin CR pertinente (24): 7/24 = 0,29. Ni siquiera con CR pertinente se llega a 0,81 (p = 0,15 entre ambos grupos de test).

(b) Sobreajuste adaptativo (iteración sobre desarrollo): el dictamen de desarrollo subió de 0,615 (prompts iniciales, `eval/iteracion-prompts/0_…`) a 0,654 y 0,731 en la iteración, y a 0,808 con las mejoras A–C (todas guiadas con desarrollo). Con el desarrollo inicial (16/26) frente a test: p = 0,12 (diferencia 0,226 sin ajuste). El patrón de `seguridad.py` (patrones escritos contra la inyección de desarrollo R-31) detecta 1/1 en desarrollo y 1/2 en test.

En contra de (b): parte de la mejora de desarrollo es real (el grafo con salida estructurada). El dictamen de test es plano entre 4 configuraciones, lo que apunta más a un techo de juicio del LLM que a ajuste fino de recuperación.

Magnitud: (a) 0,08–0,28 (central ~0,17); (b) 0,02–0,15 (cota 0,19). Confianza: (a) media-alta en el mecanismo, media en la magnitud; (b) baja.

### F5. Cita

A favor: la cita estricta es estructuralmente imposible con CR citados en test (22/25 emitidos). Con CR→artículo, 7/25 (T-09, T-10, T-15, T-18, T-21, T-22, T-26). Detalle: CR-13/14 mapean solo a a7/a10.
En contra: 16–18 de 25 citas siguen mal con cualquier criterio: CR de otro tema (T-01 CR-09, T-12 CR-08, T-27 CR-02, T-23 CR-02, T-33 CR-01), artículos irrelevantes (T-20 ar-23.3) o cita equivocada (T-30). El verificador además deja a 2 casos sin dictamen (T-32, T-36).
Magnitud (de la brecha de cita, 0,62): artefacto 0,20–0,28 (32–45 %); real 0,34–0,42. Confianza: alta.

### F6 (no prevista). Defectos de robustez revelados por test

- Consulta vaciada: `_SALUDO` = `^\s*(estimad…|buen[oa]s?\s+(d[ií]as|tardes|noches)|hola|…)[^\n]*\n?`. Todos los textos de las dos bases son de una línea (0/34 desarrollo+ciego y 34/36 test sin `\n`), así que cualquier saludo de inicio elimina todo. Casos: T-13, T-21, T-22, T-32 (4/36). Latente en desarrollo: solo R-15 (ciego) tendría saludo y quedaría vacío, pero se midió antes de esa función.
- Detector de inyección sin recuperación en T-01 (ver §4).
- Verificador de citas: abstiene en T-32 y T-36 (la salida del LLM no se encuentra literalmente).
Magnitud en dictamen: 0,03–0,06 (2 casos como máximo, T-21 está además en la zona discutible). Confianza: media-alta en el hecho; baja en el efecto (no se ha ejecutado el sistema).

---

## 6. Contrafactuales (post hoc; no sustituyen la medición oficial)

Análisis posterior al test, con un test ya consumido: sirven para entender la brecha, no para elegir ni calibrar nada. Ningún umbral ni regla se ha ajustado con estas cifras. Scripts: `s2_percase.py`, `s3_dev_vs_test.py`, `s4_cita.py`, `s6_bm25.py`, `s8_porgrupo.py`, `s9_contrafactuales.py`.

| # | Contrafactual | Oficial | Contrafactual | Cambio |
|---|---|---|---|---|
| A1 | hit@5 con CR→`articulos_boe` (todos los CR) | 16/33 = 0,485 | 23/33 = 0,697 [0,527; 0,826] | +0,21 (cota superior; 5 de los 7 casos nuevos vía CR-13/14, que entra por la consulta fija de admisibilidad en 18/36 casos de test) |
| A2 | Igual, sin CR-13/14 | 16/33 | 18/33 = 0,545 [0,380; 0,702] | +0,06 |
| A3 | Solo gold de artículos: desarrollo vs test | des 6/16 = 0,375 | test 16/33 = 0,485 | Sin brecha (p = 0,55) |
| A4 | CR→artículo en ambos splits | des 13/16 = 0,81 | test 23/33 = 0,70 | p = 0,50 |
| B1 | Dictamen sin los 5 casos discutibles | 14/36 = 0,389 | 13/31 = 0,419 [0,264; 0,592] | +0,03 |
| B2 | Cota superior: T-14, T-21, T-25, T-29 a favor del sistema | 14/36 | 18/36 = 0,500 [0,345; 0,655] | +0,11 |
| B3 | Sin los 7 casos LCCI | 14/36 | 14/29 = 0,483 [0,314; 0,656] | +0,09 |
| B4 | Si T-21 y T-32 acertaran (consulta vaciada) | 14/36 | 16/36 = 0,444 | +0,056 |
| B5 | Cota combinada: B2 + T-32 | 14/36 | 19/36 = 0,528 [0,370; 0,680] | +0,14; Fisher frente a desarrollo (21/26) p = 0,032 |
| B6 | Base mayoritaria ("siempre procede") | test 14/36 = 0,389 | des 13/26 = 0,50 | El sistema iguala la base en test |
| C1 | Cita con CR→artículo | 2/25 = 0,08 | 7/25 = 0,28 | +0,20 |
| C2 | Cita con al menos una cita en gold (sin mapeo / con mapeo) | 2/25 | 3/25 / 7/25 | |
| D1 | Consulta original frente a limpia, BM25 con la consulta del grafo (réplica exacta de la medición) | 11/33 (limpia) | 13/33 (sin limpiar) | Limpiar pierde T-22 y T-32; no gana ninguno. Desarrollo: 14/22 → 15/22 (R-22) |
| D2 | Misma réplica, no vaciando la consulta | 11/33 | 13/33 | +0,06 (T-22, T-32) |

Conclusión de los contrafactuales: ni siquiera la combinación más favorable al sistema (0,528) alcanza a desarrollo (p = 0,032). Los artefactos explican hit@5 casi entero y parte de la cita, y un máximo de unos 0,14 de los 0,42 del dictamen.

Consulta limpia (criterio 6, `s5_consulta.py` y `consulta_test.json`):
- Fracción de palabras eliminadas: test media 0,229 (0,133 sin las 4 vacías); desarrollo 0,073.
- Se eliminan nombres propios (palabras con mayúscula en medio de frase), cifras y la entidad extraída. La entidad puede incluir nombres de entidades que sí son informativos ("Banco de España", "Juzgado de Primera Instancia"): T-08, T-34 pierden "Juzgado/Primera/Instancia"/"Familia" y T-02, T-08, T-28, T-34 pierden "Banco España". El número de meses y días desaparece en T-28 ("2 meses y 4 días" → "meses y días"), y los porcentajes y cuotas de T-03, T-14, T-27, T-32.
- Casos que pierden contenido relevante: 4 con la consulta vacía (certeza: T-13, T-21, T-22, T-32), 2 con pérdida de términos judiciales (T-08, T-34; plausible), 7 con cifras de peso legal (T-03, T-14, T-16, T-25, T-27, T-28, T-32; el LLM sigue viendo el texto completo en el dictamen). El resto (≈ 20) solo pierde nombres de persona y entidad: sin pérdida.
- Efecto agregado: la consulta aislada (texto[:600], sin limpieza, top_k=20) da 17/33 = 0,515 y la del grafo 16/33: una diferencia de 1 caso. La limpieza no es la causa principal del hit@5 de test.

---

## 7. Ranking de causas y conclusión

Contribución estimada a la brecha de dictamen (0,419 = 15 casos equivalentes en 36). Rangos solapados y no aditivos; los centrales son juicios míos, no estimaciones estadísticas.

| # | Causa | Rango | Naturaleza | Confianza |
|---|---|---|---|---|
| 1 | Atajo y fuga de criterios (desarrollo escrito desde los CR; veredicto copiado del CR) | 0,08–0,28 (central ≈ 0,17) | Real | Media |
| 2 | Cobertura de dominio fuera de los CR (LCCI 0/7, trampas de inadmisión) | 0,05–0,09 | Real | Media |
| 3 | Sobreajuste adaptativo a desarrollo (iteraciones de prompts y diseño) | 0,02–0,15 (cota 0,19) | Real | Baja |
| 4 | Defectos de robustez expuestos (consulta vaciada, regex de inyección, verificador de citas) | 0,03–0,06 | Real (corregible) | Media |
| 5 | Etiquetas dudosas | 0,03–0,11 | Artefacto | Media |
| 6 | n pequeño | ≈ 0–0,05 | Ruido | Alta |

- Real (el sistema es peor de lo que parecía): ≈ 75–90 % de la brecha de dictamen. El dictamen de test iguala la base mayoritaria. 16 de los 22 dictámenes erróneos son fallos de juicio o de abstención (D1 y D6) que ningún cambio de etiqueta arregla; solo 4 involucran etiqueta discutible.
- Artefacto de medición: hit@5 (70–100 % de su brecha); cita (32–45 %); dictamen (7–26 %, de las etiquetas discutibles). La cifra de hit@5 y la de cita de test no son comparables con las de desarrollo mientras los CR no tengan equivalencia en las etiquetas de test.
- Incertidumbre: los rangos reflejan que se han hecho juicios manuales sobre 36 casos; el clasificador manual de "CR pertinente" y las 5 etiquetas discutibles son decisiones mías, expuestas en §4 para que se discutan. La conclusión cualitativa (la brecha de dictamen no es un artefacto) se mantiene con las cotas más favorables al sistema (p = 0,032).

---

## 8. Limitaciones y [no verificado]

- No he ejecutado el sistema (sin LLM ni GPU; `sentence_transformers` no está instalado en el Python del sistema). Solo se ejecutó BM25 con el `.venv` del repo, sin modelos y sin escribir en el repo, y se validó contra los JSON. Los efectos de la consulta vaciada en el pipeline híbrido + reranker + LLM son cotas, no mediciones. [no verificado]
- Solapamiento semántico: la caché `.cache/emb-BAAI_bge-m3.json` solo guarda embeddings de hojas del corpus (las consultas no se cachean: `CachedEmbedder.embed_query` no pasa por la caché). Por eso el solapamiento es solo léxico (TF-IDF, n-gramas de palabras). [no verificado el solapamiento semántico]
- El juicio sobre qué etiquetas son discutibles y qué CR son pertinentes es manual, con lectura de los artículos del BOE del repo (`data/boe`); no he contrastado con jurisprudencia ni con la Memoria del Banco de España (T-15, T-21, T-29). [no verificado]
- La procedencia de las etiquetas de test (quién y cómo las escribió) no consta en `data/`; `README-generacion.md` solo describe el split de desarrollo y ciego. [no leído]
- El split ciego se midió con un pipeline anterior y no sirve de control del pipeline final.
- Se compararon varias métricas (≈ 8): los p-valores no están corregidos salvo la nota de Bonferroni de §3.
- Los enlaces a Brown-Cai-DasGupta y Newcombe están citados de memoria y no se han abierto. [no verificado]
- Las clasificaciones D1/D2/D6 asumen que el top-5 mostrado en `por_caso.evidencias` es lo que vio el LLM; no he podido leer los prompts completos por caso ni la salida de `evaluar` más allá de las ids relevantes.
- Mi identificación de "etiqueta sólida" frente a "discutible" no resuelve a favor del sistema ningún caso ambiguo: los 5 discutibles figuran en B1 (excluidos) y B2 (cota favorable), siempre mostrando también la cifra oficial.
- Scripts y salidas intermedias: `s1_metricas.py`, `s2_percase.py` (+ `percase.json`), `s3_dev_vs_test.py`, `s4_cita.py`, `s5_consulta.py` (+ `consulta_*.json`), `s6_bm25.py` (+ `bm25_variants.json`), `s7_overlap.py` (+ `overlap.json`), `s8_porgrupo.py`, `s9_contrafactuales.py`, `boe.py` (auxiliar). Ejecutar con `PYTHONDONTWRITEBYTECODE=1`; `s6` con el Python de `.venv` del repo.
