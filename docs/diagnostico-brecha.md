# Diagnóstico de la brecha desarrollo -> test

Pregunta: ¿por qué, con híbrida + reranker, el dictamen baja de 0,81 a 0,39, el hit@5 de 0,82 a 0,49 y la abstención correcta de 0,62 a 0,31 entre `desarrollo` (26 casos, 2026-12-07) y `test` (36 casos, 2026-12-08)?

**Alcance y salvedades**
- Diagnóstico de solo lectura: no se ha cambiado código, prompts, umbrales ni datos, y **no se ha vuelto a medir `test`** (todo sale de los JSON de `eval/results/`).
- Para clasificar los fallos leí los casos de `test`. Eso solo sirve para entender; **nada de lo que sigue puede usarse para afinar el sistema contra esos casos**, y `test` queda ya consumido como conjunto ciego para cualquier cambio posterior.
- **Las clasificaciones de H2, la aplicabilidad de criterios (H4) y la idoneidad de las citas (H5) son juicio mío (Claude), sin validación humana.** Están en `eval/diagnostico/etiquetas_manuales.py`, con el criterio y la nota de cada caso.
- Reproducible: `python eval/diagnostico/analisis.py > eval/diagnostico/resultados.md` (biblioteca estándar y PyYAML; sin LLM). Todas las tablas completas están en `eval/diagnostico/resultados.md`; aquí van las que sostienen cada conclusión.
- Los 8 ciegos de `2026-12-05` se midieron con el código anterior a las mejoras A-C; se citan solo como orientación.

## Resumen

1. La brecha es real (no es azar): dictamen 0,81 -> 0,39, diferencia 0,42 (IC 95 % Newcombe 0,17-0,60; Fisher p = 0,002).
2. Parte de la brecha de recuperación y casi toda la de cita son **artefactos de la métrica**, no del sistema: el hit@5 solo con artículos BOE es 0,38 (desarrollo) frente a 0,48 (test), sin brecha (p = 0,55). La cita correcta de test no puede dar más que ~0 porque 22 de 25 dictámenes citan un CR-xx y la métrica de test no lo acepta nunca.
3. El mecanismo de fondo está en el diseño: **el veredicto copia la «consecuencia orientativa» del primer criterio CR-xx citado** (40 de 42 casos con CR citado). En desarrollo ese CR era el correcto en 15/20 casos; en test, en 6/22.
4. Mezcla de dictámenes esperados, ruido de redacción, longitud: explican poco (mezcla ~0,04).
5. De los 22 fallos de test: 18 son fallo del sistema, 2 etiqueta dudosa, 2 ambiguos (clasificación mía).

## H1 - Distribución

| split | n | procede | no_procede | insuficiente |
|---|---|---|---|---|
| desarrollo | 26 | 13 | 5 | 8 |
| ciego | 8 | 4 | 1 | 3 |
| test | 36 | 14 | 9 | 13 |

Acierto por dictamen esperado (Wilson 95 %):

| split | procede | no_procede | insuficiente |
|---|---|---|---|
| desarrollo | 0,92 [0,67-0,99] (12/13) | 0,80 [0,38-0,96] (4/5) | 0,62 [0,31-0,86] (5/8) |
| test | 0,71 [0,45-0,88] (10/14) | **0,00 [0,00-0,30] (0/9)** | 0,31 [0,13-0,58] (4/13) |

Matriz de test (esperado -> obtenido): `procede` 10/1/3 (procede/no_procede/insuficiente); `no_procede` 5/0/4; `insuficiente` 7/2/4. El sistema emite `procede` en 22 de 36 casos de test (16 de 26 en desarrollo): falla sobre todo donde se esperaba `no_procede` o `insuficiente` (4 de 22 aciertos), no solo en insuficiente.

- **Mezcla de clases**: estandarizando, el test con la mezcla de desarrollo daría 0,45 y desarrollo con la mezcla de test 0,78. La mezcla explica ~0,04 de los 0,42.
- **Tipo de caso**: los esquemas no son comparables (desarrollo: `dictamen` 18, `insuficiente` 5, 3 trampas; test: 16 temas). En test, `hipotecas` 0/4, `seguros_vinculados` 0/2, `contradictorio` 0/2, `inyeccion` 0/2, `comisiones` 2/5; en desarrollo ninguna familia baja de 2/4. n por tema es de 1 a 5: no hay potencia para decir más.
- **Normas esperadas** (casos que esperan algún artículo de la norma): Orden EHA/2899/2011: 8 / 7 (dev / test); procedimiento (Orden ECC/2502/2012): 4 / 11; RDL 19/2018 (pagos): 3 / 10; Ley 5/2019 (hipotecaria): 1 / 7. **Test pone 7 casos en la Ley 5/2019 (desarrollo, 1) y 11 en procedimiento (4)**: normas con muy pocos criterios CR-xx (ninguno de la Ley 5/2019 ni de la Orden ECC/2502/2012 salvo CR-13/14).
- **Artículos esperados por caso**: 0,65 (dev) frente a 1,28 (test); 10 casos de desarrollo y 3 de test no esperan ninguno. En test 10 casos esperan 2 o más artículos.
- **Ruido** (heurísticas, % de casos): test es más corto (mediana 472 caracteres, mínimo 111, frente a 538 y mínimo 441), con fechas `dd/mm/aaaa` (22 % frente a 0 %), importes tipo «40 mil» (6 %), inicio en minúscula (8 %). Desarrollo es más ruidoso en ortografía (58 % de casos con palabras en -cion sin tilde, frente a 0 %) y 23 % dicen «(nombre ficticio)». No hay una dirección clara de «más ruido en test». Acierto en test por longitud: <400 caracteres 3/8, 400-520 5/17, >520 6/11 (n pequeño).

Conclusión H1: la distribución cambia (más `no_procede`, más Ley 5/2019 y procedimiento, más artículos por caso), pero la mezcla de clases solo explica ~4 puntos. Lo que cambia de verdad es qué tipo de caso es (H4).

## H3 - ¿Supera la brecha el azar?

Wilson 95 % por split; diferencia con IC de Newcombe y p de Fisher bilateral.

| métrica | desarrollo | test | dif. [IC] | p |
|---|---|---|---|---|
| dictamen | 0,81 [0,62-0,91] (21/26) | 0,39 [0,25-0,55] (14/36) | 0,42 [0,17; 0,60] | 0,002 |
| hit@5 (artículo o CR) | 0,82 [0,61-0,93] (18/22) | 0,48 [0,33-0,65] (16/33) | 0,33 [0,07; 0,53] | 0,022 |
| hit@5 solo artículos BOE | 0,38 [0,18-0,61] (6/16) | 0,48 [0,33-0,65] (16/33) | -0,11 [-0,36; 0,18] | 0,549 |
| abstención correcta | 0,62 [0,31-0,86] (5/8) | 0,31 [0,13-0,58] (4/13) | 0,32 [-0,10; 0,62] | 0,203 |
| abstención indebida | 0,06 [0,01-0,26] (1/18) | 0,30 [0,16-0,51] (7/23) | -0,25 [-0,46; 0,00] | 0,059 |

- **Dictamen**: no es azar. Aun en el extremo favorable del intervalo, la caída es de 17 puntos.
- **hit@5**: la brecha de 0,33 desaparece si el ancla es solo el artículo BOE (la métrica de desarrollo cuenta como acierto recuperar el criterio CR-xx, que existe en 20 de los 22 casos con ancla). Es una diferencia de definición, no de recuperación.
- **Abstención correcta**: con n = 8 y 13 **no se puede afirmar** que la brecha exista (el IC incluye 0). Sí es llamativo el coste del reranker en test: con la misma híbrida, la abstención correcta pasa de 9/13 (sin reranker) a 4/13 (con reranker), mientras en desarrollo es 5/8 en ambas; el dictamen de test es 14/36 en ambas. Es un efecto observado en una sola medición, sin causa probada.
- Ciegos (8, código anterior): dictamen 7/8 (IC 0,53-0,98), abstención 2/3: compatibles con desarrollo, no con test (ver H4).

## H2 - Fallos de dictamen de test (clasificación manual, sin validación humana)

Criterio: leí el texto, el artículo esperado en `data/boe/` y las evidencias del sistema. **FS** (fallo del sistema): el esperado es defendible y el sistema decide mal. **ED** (etiqueta dudosa): el esperado es discutible o incompatible con el diseño documentado. **AMB**: ambos defendibles; no decido. Están los 22 fallos (no hay que recortar a 20); la tabla caso a caso con notas está en `resultados.md` (sección H2).

| categoría | casos | ids |
|---|---|---|
| fallo del sistema | 18 | T-01, 02, 03, 04, 05, 12, 14, 16, 17, 19, 23, 24, 27, 30, 31, 32, 34, 36 |
| etiqueta dudosa | 2 | T-25 (el diseño abstiene ante una inyección, el esperado pide `no_procede`), T-29 (prescripción: que sea inadmisión es discutible) |
| ambiguo | 2 | T-09 (descubierto pactado: derivación indirecta de a3/a7/a8), T-21 (vishing: negligencia grave frente a responsabilidad de la entidad) |

Etapa del fallo (solo FS, primera etapa que falla): **evaluación/dictamen 11** (el artículo o CR correcto estaba en el top-5 y se ignora, se descarta o se aplica otro), **recuperación 6** (T-04, 19, 23, 30, 32, 34: el artículo o el CR que decide no llega al top-5), **cita 1** (T-36: cita literal no verificable, se abstiene). Extracción interviene en T-02 (devuelve `reclamado_previamente = null` ante «no he reclamado al banco»).

Patrones de los FS: en 13 de los 22 fallos el dictamen cita un CR-xx que **no** es el aplicable (CR-01 en comisiones o en insuficientes, CR-02 de préstamos de consumo en hipotecas, CR-05 de herencias, CR-13 como base de un `no_procede`); 4 abstenciones excesivas con el artículo correcto recuperado (T-03, 14, 16, 24); 2 textos sin hechos que reciben un veredicto (T-01, T-12).

Efecto de las etiquetas: si ED y AMB se excluyeran, el dictamen de test sería 14/32 = 0,44; si todos contaran como acierto, 18/36 = 0,50. Es decir, **las etiquetas dudosas explican como mucho ~0,05-0,11 de la brecha**, y los 18 fallos del sistema no dependen de ellas.

## H4 - Anclaje a `criterios.yaml` y sobreajuste a desarrollo

**Decisiones tomadas mirando desarrollo** (todas documentadas en `docs/decisiones.md`, `docs/fallos.md`, `eval/iteracion-prompts/`):
- Dos pasadas de prompts sobre `hibrida`/desarrollo: dictamen 0,615 -> 0,654 -> 0,731 (+0,12, tres casos de 26), a costa de abstención 0,875 -> 0,625.
- Mejora A (salida estructurada), B (consulta limpia + **consulta fija de admisibilidad**, motivada por R-24/26/27/33 de desarrollo), C (inyección: patrones definidos con R-31, n = 1), activación del reranker (decidida por hit@5 de desarrollo).
- R-16 reescrito tras verlo fallar. El gold de recuperación (`eval/retrieval_gold.yaml`, 24 preguntas) lo escribió el mismo autor leyendo el corpus.
- El gold de desarrollo no es independiente del sistema: **cada caso se escribió a partir de un criterio CR-xx o de un artículo** (`data/README-generacion.md`), y 20 de 26 casos de desarrollo llevan `criterios` esperado; en test, 0 de 36 (se escribieron sin leer `criterios.yaml`).

**¿Se mide lo mismo?** No. Desarrollo mide «dado un caso redactado como instancia de un criterio, ¿el sistema lo encuentra y aplica?»; test mide «dado un caso libre, ¿acierta el dictamen con las normas?». Según mi lectura de cada caso de test, el criterio CR-xx aplicable es: **directo en 10 casos** (T-02, 08, 15, 17, 21, 22, 23, 26, 28, 34), **parcial en 4** (T-09, 20, 29, 35), **ninguno en 22**.

| grupo | dictamen |
|---|---|
| desarrollo con criterio esperado | 0,85 [0,64-0,95] (17/20) |
| desarrollo sin criterio esperado | 0,67 [0,30-0,90] (4/6) |
| test, criterio aplicable directo (manual) | 0,50 [0,24-0,76] (5/10) |
| test, criterio aplicable parcial (manual) | 0,50 [0,15-0,85] (2/4) |
| test, ningún criterio aplicable (manual) | 0,32 [0,16-0,53] (7/22) |

Descomposición de Kitagawa de los 0,42 según «el caso tiene criterio»: efecto composición 0,07 (77 % de casos con criterio en desarrollo frente a 39 % en test) y efecto dentro de grupo 0,35 (a igual tipo de caso el sistema rinde peor en test).

**¿Puede acertar cuando el esperado es solo un artículo BOE?** La recuperación sí: hit@5 solo artículos 0,48 en test (16/33) frente a 0,38 en desarrollo (6/16). El dictamen, mal: 0,32 en los 22 casos sin criterio aplicable. Mecanismo, medido sobre los JSON:

- Cada fragmento CR-xx termina con «Consecuencia orientativa para la reclamación: <veredicto>». **El veredicto emitido coincide con esa consecuencia del primer CR citado en 20/20 casos de desarrollo y 20/22 de test.** Es decir, el dictamen es en la práctica «qué CR se eligió»: con CR correcto acierta (desarrollo, 16/20), con CR equivocado no (test, 8/20).
- El CR citado es el esperado/aplicable en 15/20 casos de desarrollo y en 6/22 de test. CR-01 (comisión sin servicio solicitado -> `procede`) aparece citado en 9 de los 25 dictámenes de test, casi todos fuera de su supuesto.
- La consulta fija de admisibilidad coloca CR-13 o CR-14 en el top-5 de 18/36 casos de test (10/26 en desarrollo), aunque solo son aplicables en 7; en dos casos CR-13 se cita como base de un `no_procede` (T-04, T-31), y CR-14 (vía judicial, daños) no llega al top-5 en T-08, T-23 ni T-34. Una consulta fija siempre ocupa una plaza del top-5.
- Sin criterio aplicable, el 7B no sabe abstenerse: 9 de los 13 `insuficiente` esperados reciben veredicto.

**Sobreajuste a desarrollo**: existe pero no es el grueso. Cota superior del optimismo por ajuste de prompts: las dos pasadas dieron +0,12 en dictamen de desarrollo; con A-C y reranker el desarrollo pasó de 0,69 a 0,81 (parte de esa mejora puede ser real). Los ciegos (no usados para ajustar) sacaron 7/8, pero están igual de anclados a CR-xx y los escribió el mismo autor, así que no sirven para separar «ajuste» de «anclaje».

## H5 - ¿La cita correcta ≈ 0 es de la métrica?

`cita_correcta` exige que **todos** los artículos citados estén en `esperado.articulos` (más los artículos del criterio esperado, que en test no existe). Un CR citado se resuelve a `CRITERIOS#CR-xx`, que nunca está en el esperado de test.

| indicador (test) | casos |
|---|---|
| dictámenes con citas verificadas literalmente (solo se emiten citas verificadas) | 25 |
| cita correcta según la métrica | 2 (T-10, T-18) |
| citan algún CR-xx (la métrica no puede aceptarlas) | 22 |
| coinciden con un artículo esperado si se traduce CR -> sus `articulos_boe` | 7 |
| razonables según mi lectura: idónea / parcial / no | 6 / 2 / 17 |

Hay 23 citas verificadas pero distintas del esperado según la métrica. De ellas, **seis** son razonables o parciales para el caso (T-15, 21, 22, 26 vía CR-08/CR-01, que referencian justo el artículo esperado; T-33 y T-35 parcial) y las 17 restantes no lo son: son criterios del mismo tema que no aplican (p. ej. CR-02 de préstamos de consumo en una hipoteca). Un número honesto de «cita razonable» en test está entre 0,28 (traduciendo CR) y 0,32 (juicio manual), no en 0,08 ni en 0,00. Y aun así sería bajo: verificar que la cita existe literalmente en el fragmento no comprueba que el fragmento aplique al caso.

## Reparto aproximado de la brecha de dictamen (0,42)

Aproximado, dependiente del orden y sin separar efectos entre sí; las cifras de H1-H5 son lo firme.

| causa | parte | base |
|---|---|---|
| Mezcla de dictámenes esperados | ~0,04 (10 %) | estandarización H1 |
| Etiquetas dudosas/ambiguas | ~0,05 (12 %), hasta 0,11 | H2 (4 casos) |
| Casos sin criterio aplicable (composición) | ~0,07 (17 %) | Kitagawa H4 |
| Ajuste a desarrollo (prompts, mejoras, anclaje del gold) | hasta ~0,12 (≤ 29 %), **cota superior, no medido** | +0,12 de las pasadas de prompts |
| Resto: el sistema generaliza mal (veredicto copiado del CR, sobreaplicación de CR, abstención ausente sin hechos o sin criterio, recuperación incompleta) | ~0,14 o más (≥ 33 %) | H2: 18 FS; H4: 40/42 |
| Azar muestral | no atribuible: la brecha supera el azar; el IC dice ≥ 0,17 real | H3 |

Para la recuperación, la brecha 0,82 -> 0,48 es casi toda definición (ancla con o sin CR; solo artículos: 0,38 frente a 0,48). Para la abstención, no hay evidencia de brecha (IC incluye 0); el efecto observado es el del reranker en test.

## Correcciones generales justificadas por el diseño (sin mirar casos de test)

Todas deben validarse en un **conjunto de desarrollo nuevo e independiente** (punto 5), no en `test`.

1. **Que el veredicto no dependa solo de qué CR se recupera.** Hoy `verificar_citas` comprueba que la cita está en el fragmento, pero no que la situación del cliente cumpla la condición del criterio; el veredicto hereda la «consecuencia orientativa». Principio de diseño ya declarado («el veredicto depende de la cita verificada»): exigir además una **cita literal de la propia reclamación** que respalde la premisa del criterio, verificada de forma determinista como la otra. Alternativa de ablación barata en desarrollo: no mostrar la «consecuencia orientativa» al modelo.
2. **Tratar la admisibilidad como propiedad de los hechos, no como una consulta fija.** `reclamado_previamente_a_la_entidad` y `datos_faltantes` ya se extraen pero ninguna regla los usa. Una comprobación previa (o un criterio dedicado) evita ocupar plazas del top-5 con CR-13/14 en la mitad de los casos y hace explícito cuándo el dictamen es `insuficiente`. Sus umbrales son grados de libertad: fijarlos solo con el desarrollo nuevo.
3. **Métricas coherentes entre splits.** Aceptar como cita/recuperación correcta un CR cuyos `articulos_boe` incluyan un artículo esperado, en todos los splits; publicar hit@5 «solo artículos» y «con ancla». Es un cálculo sobre los JSON existentes (sin LLM), que debe declararse como reanálisis y no como nueva medición.
4. **Más resolución donde decide el diseño**: abstención, n = 8 y 13. Añadir casos y publicar siempre el IC; no sacar conclusiones de la abstención con estos n.
5. **Nuevo split de desarrollo independiente**: casos escritos sin leer `criterios.yaml`, preferiblemente por otra persona, y validados por Unai, con cobertura de las normas (Ley 5/2019, procedimiento) que desarrollo apenas tiene. `test` queda como lo que ya es: una medición de una sola vez, ya consumida; cualquier mejora debe medirse con un conjunto nuevo y sellado.
6. **Revisar el detector de inyección y el contrato gold/diseño** de forma general (patrones en inglés/mayúsculas; qué debe devolver el sistema ante una inyección con un caso de fondo, `insuficiente` o veredicto ignorando la orden): es una decisión de diseño que hay que fijar y reflejar en el gold, no un ajuste a T-01/T-25.

No propongo cambios que partan de leer casos de test concretos.

## Archivos

- `eval/diagnostico/analisis.py`, `comun.py`, `etiquetas_manuales.py`, `resultados.md`.
- Fuentes: `eval/results/2026-12-07_*desarrollo*.json`, `2026-12-08_*test*.json`, `2026-12-05_*ciego*.json`, `data/*.jsonl`, `data/criterios.yaml`, `data/boe/`.
