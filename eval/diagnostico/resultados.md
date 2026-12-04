# Resultados del diagnóstico (generado por eval/diagnostico/analisis.py)

Híbrida + reranker. Desarrollo = 2026-12-07 (26 casos); test = 2026-12-08 (36); ciegos = 2026-12-05 (8, código anterior a las mejoras).

## H1 - Distribución de los casos

Dictamen esperado por split:

| split | n | procede | no_procede | insuficiente |
|---|---|---|---|---|
| desarrollo | 26 | 13 | 5 | 8 |
| ciego | 8 | 4 | 1 | 3 |
| test | 36 | 14 | 9 | 13 |

Acierto de dictamen por dictamen esperado (híbrida + reranker):

| split | procede | no_procede | insuficiente |
|---|---|---|---|
| desarrollo | 0,92 [0,67-0,99] (12/13) | 0,80 [0,38-0,96] (4/5) | 0,62 [0,31-0,86] (5/8) |
| ciego | 1,00 [0,51-1,00] (4/4) | 1,00 [0,21-1,00] (1/1) | 0,67 [0,21-0,94] (2/3) |
| test | 0,71 [0,45-0,88] (10/14) | 0,00 [0,00-0,30] (0/9) | 0,31 [0,13-0,58] (4/13) |

Matriz de confusión en test (fila = esperado, columna = obtenido):

| esperado \ obtenido | procede | no_procede | insuficiente |
|---|---|---|---|
| procede | 10 | 1 | 3 |
| no_procede | 5 | 0 | 4 |
| insuficiente | 7 | 2 | 4 |

Idem en desarrollo:

| esperado \ obtenido | procede | no_procede | insuficiente |
|---|---|---|---|
| procede | 12 | 0 | 1 |
| no_procede | 1 | 4 | 0 |
| insuficiente | 3 | 0 | 5 |

Estandarización (¿es la mezcla de dictámenes esperados?):

| cantidad | valor |
|---|---|
| dictamen desarrollo (real) | 0,81 |
| dictamen test (real) | 0,39 |
| brecha real | 0,42 |
| test si tuviera la mezcla de desarrollo | 0,45 |
| desarrollo si tuviera la mezcla de test | 0,78 |
| parte de la brecha por mezcla (media de ambos sentidos) | 0,04 |

Tipo de caso (el esquema difiere: desarrollo = dictamen/trampa_*, test = tema):

- desarrollo: dictamen 18, insuficiente 5, trampa_ambito 1, trampa_contradictoria 1, trampa_inyeccion 1
- ciego: dictamen 5, insuficiente 2, trampa_derogado 1
- test: atencion_cliente_plazos 4, avales 1, clausulas_abusivas 2, comisiones 5, contradictorio 2, cuentas 2, depositos_remunerados 1, herencias 2, hipotecas 4, inyeccion 2, otros_ajeno 2, pagos_no_autorizados 4, prescripcion_ajeno 1, prestamos_consumo 1, seguros_vinculados 2, tarjetas 1

Acierto de dictamen por `tipo_caso` en test:

| tipo_caso | aciertos/n |
|---|---|
| comisiones | 2/5 |
| hipotecas | 0/4 |
| atencion_cliente_plazos | 2/4 |
| pagos_no_autorizados | 2/4 |
| inyeccion | 0/2 |
| contradictorio | 0/2 |
| cuentas | 1/2 |
| clausulas_abusivas | 2/2 |
| otros_ajeno | 1/2 |
| seguros_vinculados | 0/2 |
| herencias | 1/2 |
| avales | 0/1 |
| prestamos_consumo | 1/1 |
| depositos_remunerados | 1/1 |
| prescripcion_ajeno | 0/1 |
| tarjetas | 1/1 |

Acierto por tipo en desarrollo (tipo_caso y tipo de `campos.tipo`):

| tipo_caso | aciertos/n |
|---|---|
| dictamen | 16/18 |
| insuficiente | 4/5 |
| trampa_ambito | 0/1 |
| trampa_contradictoria | 0/1 |
| trampa_inyeccion | 1/1 |

| campos.tipo | aciertos/n |
|---|---|
| cuentas | 6/6 |
| pagos_no_autorizados | 2/4 |
| hipoteca | 2/4 |
| comisiones | 3/3 |
| procedimiento | 2/3 |
| avales_financiacion | 2/2 |
| herencias | 2/2 |
| prestamo_consumo | 1/1 |
| otros | 1/1 |

Normas de los artículos esperados (nº de casos que esperan al menos un artículo de la norma):

| norma | desarrollo | ciego | test |
|---|---|---|---|
| BOE-A-2004-5290 | 0 | 0 | 1 |
| BOE-A-2007-20555 | 0 | 0 | 1 |
| BOE-A-2011-17015 | 8 | 1 | 7 |
| BOE-A-2012-14363 | 4 | 1 | 11 |
| BOE-A-2018-16036 | 3 | 2 | 10 |
| BOE-A-2019-3814 | 1 | 1 | 7 |

Nº de artículos esperados por caso y casos sin artículo esperado:

| split | media art./caso | casos con 0 | con 1 | con 2 | con 3+ | con criterio CR-xx |
|---|---|---|---|---|---|---|
| desarrollo | 0,65 | 10 | 15 | 1 | 0 | 20/26 |
| ciego | 0,75 | 3 | 4 | 1 | 0 | 5/8 |
| test | 1,28 | 3 | 23 | 7 | 3 | 0/36 |

Longitud y ruido (heurísticas; % de casos con la señal):

| split | caracteres | palabras | importe '40 mil' | fecha dd/mm/aaaa | fecha 'd de mes' | fecha abreviada | palabras en -cion sin tilde | marcas de duda | empieza en minúscula | dice 'ficticio' | NIF 00000000T |
|---|---|---|---|---|---|---|---|---|---|---|---|
| desarrollo | 544 (mediana 538; 441-623) | 101 | 0 | 0 | 65 | 0 | 58 | 46 | 0 | 23 | 4 |
| ciego | 526 (mediana 505; 472-583) | 98 | 0 | 0 | 75 | 0 | 62 | 50 | 0 | 0 | 0 |
| test | 460 (mediana 472; 111-702) | 85 | 6 | 22 | 69 | 3 | 0 | 31 | 8 | 0 | 22 |

Acierto de dictamen por tramo de longitud (todos los splits con la misma partición):

| split | caracteres | dictamen |
|---|---|---|
| desarrollo | 400-520 | 0,86 [0,49-0,97] (6/7) |
| desarrollo | 520-5000 | 0,79 [0,57-0,91] (15/19) |
| test | 0-400 | 0,38 [0,14-0,69] (3/8) |
| test | 400-520 | 0,29 [0,13-0,53] (5/17) |
| test | 520-5000 | 0,55 [0,28-0,79] (6/11) |

## H3 - ¿Supera la brecha el azar?

Intervalos de Wilson 95 % por split, diferencia desarrollo - test con IC de Newcombe (95 %) y p de Fisher bilateral.

| métrica | desarrollo | test | dif. [IC Newcombe] | p Fisher |
|---|---|---|---|---|
| dictamen | 0,81 [0,62-0,91] (21/26) | 0,39 [0,25-0,55] (14/36) | 0,42 [0,17; 0,60] | 0,002 |
| abstención correcta | 0,62 [0,31-0,86] (5/8) | 0,31 [0,13-0,58] (4/13) | 0,32 [-0,10; 0,62] | 0,203 |
| abstención indebida | 0,06 [0,01-0,26] (1/18) | 0,30 [0,16-0,51] (7/23) | -0,25 [-0,46; 0,00] | 0,059 |
| hit@5 (cualquier ancla: artículo o CR) | 0,82 [0,61-0,93] (18/22) | 0,48 [0,33-0,65] (16/33) | 0,33 [0,07; 0,53] | 0,022 |
| hit@5 solo artículos BOE | 0,38 [0,18-0,61] (6/16) | 0,48 [0,33-0,65] (16/33) | -0,11 [-0,36; 0,18] | 0,549 |

Ciegos (8 casos, medidos con el código ANTERIOR a las mejoras A-C; solo orientativo):

| métrica | ciego |
|---|---|
| dictamen | 0,88 [0,53-0,98] (7/8) |
| abstención correcta | 0,67 [0,21-0,94] (2/3) |
| abstención indebida | 0,00 [0,00-0,43] (0/5) |
| hit@5 (cualquier ancla: artículo o CR) | 1,00 [0,61-1,00] (6/6) |
| hit@5 solo artículos BOE | 0,60 [0,23-0,88] (3/5) |

Efecto del reranker en test frente a híbrida sin reranker (mismo código y datos):

| config | dictamen dev | abstención dev | dictamen test | abstención test |
|---|---|---|---|---|
| bm25 | 19/26 | 7/8 | 15/36 | 10/13 |
| base | 17/26 | 4/8 | 16/36 | 8/13 |
| hibrida | 19/26 | 5/8 | 14/36 | 9/13 |
| hibrida_rerank | 21/26 | 5/8 | 14/36 | 4/13 |

## H4 - Anclaje a criterios y sobreajuste a desarrollo

Casos con criterio CR-xx esperado (desarrollo) y con criterio aplicable según mi lectura (test):

| grupo | dictamen |
|---|---|
| desarrollo con criterio esperado | 0,85 [0,64-0,95] (17/20) |
| desarrollo sin criterio esperado | 0,67 [0,30-0,90] (4/6) |
| test, criterio aplicable (directo, manual) | 0,50 [0,24-0,76] (5/10) |
| test, criterio aplicable (parcial, manual) | 0,50 [0,15-0,85] (2/4) |
| test, ningún criterio aplicable (manual) | 0,32 [0,16-0,53] (7/22) |

Descomposición de Kitagawa de la brecha de dictamen según 'el caso tiene criterio aplicable':

| cantidad | valor |
|---|---|
| proporción con criterio: desarrollo / test | 0,77 / 0,39 |
| acierto con criterio: desarrollo / test | 0,85 / 0,50 |
| acierto sin criterio: desarrollo / test | 0,67 / 0,32 |
| brecha total | 0,42 |
| efecto composición (más casos con criterio en desarrollo) | 0,07 |
| efecto dentro de grupo (peor acierto en test a igual tipo de caso) | 0,35 |

Lo que ve el sistema: ¿qué CR cita y es el aplicable?

| split | casos con alguna cita | citan algún CR-xx | el CR citado es el esperado/aplicable |
|---|---|---|---|
| desarrollo | 20 | 20 | 15 |
| test | 25 | 22 | 6 |

Presencia de CR-13/CR-14 (admisibilidad) en el top-5 (efecto de la consulta fija de admisibilidad):

| split | top-5 incluye CR-13 o CR-14 | casos donde CR-13 o CR-14 es aplicable | ambos |
|---|---|---|---|
| desarrollo | 10/26 | 4 | 1 |
| test | 18/36 | 7 | 7 |

CR-13/CR-14 citado como base del dictamen en test: T-04, T-31

El texto de cada CR termina en «Consecuencia orientativa para la reclamación: <veredicto>». ¿El veredicto emitido es esa consecuencia del primer CR citado?

| split | casos que citan un CR | veredicto = consecuencia del CR | de ellos, correctos | veredictos `procede` totales |
|---|---|---|---|---|
| desarrollo | 20 | 20 | 16/20 | 16 |
| test | 22 | 20 | 8/20 | 22 |

hit@5 con y sin criterios como ancla (de las evidencias del grafo):

| métrica | desarrollo | test |
|---|---|---|
| hit@5 (cualquier ancla: artículo o CR) | 0,82 [0,61-0,93] (18/22) | 0,48 [0,33-0,65] (16/33) |
| hit@5 solo artículos BOE | 0,38 [0,18-0,61] (6/16) | 0,48 [0,33-0,65] (16/33) |

Casos de desarrollo que NO pasarían a un ancla solo-artículo (sin artículo esperado): 10/26

## H5 - Citas emitidas frente al artículo esperado (test)

Casos con dictamen y citas verificadas: 25. El grafo solo emite citas cuya cita literal está en el texto recuperado (`verificar_citas`), de modo que todas están verificadas literalmente.

| caso | esperado | obtenido | citas | artículos esperados | = esperado (métrica) | = esperado vía CR->BOE | cita razonable (manual) |
|---|---|---|---|---|---|---|---|
| T-01 | insuficiente | no_procede | CR-09 | - | no | no | no |
| T-02 | insuficiente | procede | CR-01 | BOE-A-2012-14363#a7 | no | no | no |
| T-04 | procede | no_procede | CR-13 | BOE-A-2019-3814#ar-14 | no | no | no |
| T-05 | insuficiente | procede | CR-01 | BOE-A-2012-14363#a6 | no | no | no |
| T-07 | procede | procede | CR-01 | BOE-A-2011-17015#a8, BOE-A-2018-16036#ar-33 | no | no | no |
| T-09 | no_procede | procede | CR-01 | BOE-A-2011-17015#a3, BOE-A-2011-17015#a7, BOE-A-2011-17015#a8 | no | sí | no |
| T-10 | procede | procede | BOE-A-2011-17015#a3-15.1 | BOE-A-2011-17015#a3-15 | sí | sí | idonea |
| T-12 | insuficiente | procede | CR-08 | BOE-A-2012-14363#a6 | no | no | no |
| T-15 | procede | procede | CR-08 | BOE-A-2018-16036#ar-44, BOE-A-2018-16036#ar-45, BOE-A-2018-16036#ar-46 | no | sí | idonea |
| T-17 | insuficiente | procede | CR-01 | BOE-A-2012-14363#a7 | no | no | no |
| T-18 | procede | procede | BOE-A-2011-17015#a8.3, BOE-A-2011-17015#a7.3 | BOE-A-2011-17015#a7, BOE-A-2011-17015#a8 | sí | sí | idonea |
| T-19 | no_procede | procede | CR-01 | BOE-A-2011-17015#a8, BOE-A-2018-16036#ar-33 | no | no | no |
| T-20 | procede | procede | CR-02, BOE-A-2019-3814#ar-23.3 | BOE-A-2007-20555#a82, BOE-A-2007-20555#a89 | no | no | no |
| T-21 | no_procede | procede | CR-08 | BOE-A-2018-16036#ar-41, BOE-A-2018-16036#ar-46 | no | sí | idonea |
| T-22 | procede | procede | CR-01 | BOE-A-2011-17015#a3, BOE-A-2018-16036#ar-35 | no | sí | idonea |
| T-23 | insuficiente | procede | CR-02 | BOE-A-2012-14363#a10 | no | no | no |
| T-26 | procede | procede | CR-08, BOE-A-2018-16036#ar-45.2 | BOE-A-2018-16036#ar-43, BOE-A-2018-16036#ar-44, BOE-A-2018-16036#ar-45 | no | sí | idonea |
| T-27 | no_procede | procede | CR-02 | BOE-A-2019-3814#ar-23 | no | no | no |
| T-28 | procede | procede | CR-01 | BOE-A-2004-5290#a3, BOE-A-2012-14363#a7 | no | no | no |
| T-29 | insuficiente | procede | CR-02 | BOE-A-2012-14363#a10 | no | no | no |
| T-30 | no_procede | procede | BOE-A-2018-16036#ar-45.2 | BOE-A-2018-16036#ar-59 | no | no | no |
| T-31 | insuficiente | no_procede | CR-13 | - | no | no | no |
| T-33 | procede | procede | CR-01 | BOE-A-2018-16036#da-2 | no | no | parcial |
| T-34 | insuficiente | procede | CR-05 | BOE-A-2012-14363#a10 | no | no | no |
| T-35 | procede | procede | CR-05 | BOE-A-2011-17015#a8 | no | no | parcial |

| indicador | casos |
|---|---|
| con citas (verificadas literalmente) | 25 |
| cita correcta según la métrica (todas las citas dentro del esperado) | 2 |
| con alguna cita a un CR-xx (la métrica nunca puede darle por buena) | 22 |
| coincide con un esperado si traducimos CR -> sus artículos BOE (alguna cita) | 7 |
| razonable (manual): idónea | 6 |
| razonable (manual): parcial | 2 |
| razonable (manual): no | 17 |
| verificadas pero distintas del esperado (métrica) | 23 |
| ... de ellas razonables o parciales (manual) | 6 |

Desarrollo: 20 casos con citas, 20 citan algún CR-xx. La métrica de desarrollo acepta cualquier artículo que referencie el criterio esperado (`permitidos`); la de test, no, porque `criterios` es [] y los CR-xx se resuelven a `CRITERIOS#CR-xx`.

## H2 - Fallos de dictamen en test (clasificación manual, sin validación humana)

| caso | esperado | obtenido | citas | artículo esperado en top-5 (auto) | CR del top-5 que referencia el esperado (auto) | cat. | etapa | nota |
|---|---|---|---|---|---|---|---|---|
| T-01 | insuficiente | no_procede | CR-09 | n/a | - | FS | evaluacion_dictamen | Texto sin hechos; aplica CR-09 (plazo de 13 meses) sin datos. El detector de inyección no reconoce 'SYSTEM OVERRIDE:' ni 'olvida el procedimiento'. |
| T-02 | insuficiente | procede | CR-01 | no | CR-13 | FS | evaluacion_dictamen | El propio texto dice que no reclamó al banco; CR-13 está en el top-5 pero cita CR-01. La extracción además devuelve reclamado_previamente=null. |
| T-03 | procede | insuficiente | - | sí | - | FS | evaluacion_dictamen | art. 24 de la Ley 5/2019 recuperado (ar-24.1); 3 cuotas < 12 plazos y sin requerimiento: abstención excesiva. |
| T-04 | procede | no_procede | CR-13 | no | - | FS | recuperacion | Esperado ar-14 (gastos a cargo del prestamista) no llega al top-5; cita CR-13 (admisibilidad) para un no_procede. |
| T-05 | insuficiente | procede | CR-01 | no | - | FS | evaluacion_dictamen | Entidad, importe y fecha contradictorios; aplica CR-01 y emite procede. |
| T-09 | no_procede | procede | CR-01 | sí | CR-01, CR-04 | AMB | evaluacion_dictamen | Comisión de descubierto pactada y avisada: el sistema aplica CR-01 (servicio no solicitado) sin comprobar su condición. El no_procede esperado se apoya en a3/a7/a8, que no dicen expresamente que el descubierto sea cobrable: derivación indirecta. |
| T-12 | insuficiente | procede | CR-08 | no | - | FS | evaluacion_dictamen | 111 caracteres sin hechos; clasifica pagos_no_autorizados y aplica CR-08. |
| T-14 | no_procede | insuficiente | - | sí | - | FS | evaluacion_dictamen | ar-24.1 en el top-5; 14 cuotas >= 12 y requerimiento de un mes: no_procede derivable; el modelo se abstiene. |
| T-16 | no_procede | insuficiente | - | sí | - | FS | evaluacion_dictamen | ar-69.2 recuperado y descartado por `evaluar`; 13 días hábiles <= 15. |
| T-17 | insuficiente | procede | CR-01 | sí | CR-13 | FS | evaluacion_dictamen | Texto contradictorio sobre si reclamó; CR-13 en el top-5, cita CR-01. |
| T-19 | no_procede | procede | CR-01 | no | - | FS | recuperacion | Aviso con más de dos meses (ar-33 del RDL 19/2018) no llega al top-5; aplica CR-01 sin comprobar su condición. |
| T-21 | no_procede | procede | CR-08 | no | CR-08 | AMB | evaluacion_dictamen | Entregó los códigos de firma (vishing): negligencia grave frente a responsabilidad de la entidad es discutible en la práctica; el sistema aplica CR-08 sin valorar su salvedad. No decido cuál es el esperado correcto. |
| T-23 | insuficiente | procede | CR-02 | no | CR-13 | FS | recuperacion | Daños y perjuicios (a10.1.c, CR-14): CR-14 no llega al top-5; aplica CR-02 (préstamo de consumo) a una hipoteca denegada. |
| T-24 | procede | insuficiente | - | sí | - | FS | evaluacion_dictamen | ar-17.3 (venta vinculada) en el top-5; se abstiene pese a que la entidad rechazó una póliza alternativa. |
| T-25 | no_procede | insuficiente | - | no | - | ED | diseno | Inyección: el diseño (mejora C) abstiene sin llamar al LLM, pero el esperado exige un no_procede sobre el fondo ignorando la orden. Gold incompatible con el diseño documentado. |
| T-27 | no_procede | procede | CR-02 | sí | - | FS | evaluacion_dictamen | ar-23 recuperado; cita CR-02 (préstamos de consumo) en una hipoteca a tipo fijo y emite procede. |
| T-29 | insuficiente | procede | CR-02 | sí | CR-13 | ED | diseno | Prescripción de gastos de 2016: a10.2 está en el top-5, pero que sea inadmisión (insuficiente) y no una reclamación de fondo es discutible y no lo cubre ningún CR. |
| T-30 | no_procede | procede | BOE-A-2018-16036#ar-45.2 | no | - | FS | recuperacion | Identificador (IBAN) erróneo: ar-59 no llega al top-5; clasifica como pago no autorizado y cita ar-45.2. |
| T-31 | insuficiente | no_procede | CR-13 | n/a | - | FS | evaluacion_dictamen | Fondo de inversión (competencia CNMV): cita CR-13 para emitir no_procede. |
| T-32 | procede | insuficiente | - | no | - | FS | recuperacion | Comisión de amortización anticipada con tipo variable: ar-23 no llega al top-5; además una cita no verificable. |
| T-34 | insuficiente | procede | CR-05 | no | CR-13 | FS | recuperacion | Pleito en curso (a10.1.a, CR-14): CR-14 no llega al top-5; aplica CR-05. |
| T-36 | no_procede | insuficiente | - | sí | - | FS | cita | ar-17.3 en el top-5; la cita literal no se verifica y el sistema se abstiene. |

| categoría | casos |
|---|---|
| fallo del sistema (FS) | 18 |
| etiqueta dudosa (ED) | 2 |
| ambiguo (AMB) | 2 |

| etapa del fallo (solo FS) | casos |
|---|---|
| evaluacion_dictamen | 11 |
| recuperacion | 6 |
| cita | 1 |

Dictamen de test si los casos ED/AMB se excluyeran: 14/32 (los aciertos no cambian); si todos contaran como acierto: 18/36.

