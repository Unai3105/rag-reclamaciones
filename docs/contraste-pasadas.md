# Contraste de las dos pasadas de especialistas

Tras la caída desarrollo -> test (dictamen 0,81 -> 0,39) se hicieron dos pasadas independientes
de diagnóstico, de investigación y de diseño de mejoras. Este documento las compara y dice qué
se decidió y por qué. Qué prompt usó cada pasada: `docs/prompts-especialistas/README.md`.

Fuentes: pasada 1 = `docs/diagnostico-brecha.md` (diagnóstico y, en su apartado «Correcciones
generales», el diseño) y `docs/prompts-especialistas/pasada1-investigacion.md`; pasada 2 =
`pasada2-diagnostico.md`, `pasada2-investigacion.md` y `pasada2-diseno-mejoras.md` (misma carpeta).
La pasada 1 no tuvo un documento de diseño separado: su diseño son las «correcciones generales»
del diagnóstico y las «mejoras recomendadas» de su investigación. Todas las cifras son de
agentes de Claude sobre 36 casos de `test` sin validar por una persona; ninguna pasada tiene
validación humana.

## Diagnóstico

| Tema | Pasada 1 | Pasada 2 | Coinciden | Qué se decidió y por qué |
|---|---|---|---|---|
| La brecha de dictamen es real | 0,81 -> 0,39, IC Newcombe [0,17-0,60], Fisher p = 0,002 | Igual (p = 0,0016) | Sí | Se toma como real. |
| Cuánto es real | Parte del azar y etiquetas, «≥ 33 % resto: el sistema generaliza mal» | ≈ 75-90 % real, el sistema era peor de lo que parecía | Dirección sí; cuantía no | Se asume la lectura de la pasada 2 como cota alta, con rangos solapados y juicio manual en ambas; no se usa para nada decisorio. |
| hit@5 y cita de `test` | Artefacto: `test` no etiqueta CR-xx; el 0,82 de desarrollo cuenta CR como acierto | Igual; hit@5 solo-artículos 0,375 frente a 0,485 | Sí | Métrica v2 (criterio = sus artículos BOE) en todos los splits, siempre junto a la v1 estricta. |
| Consulta limpia | Mencionada como corrección general, sin cifrar | Bug concreto: `_SALUDO` usa `[^\n]*`, vacía la consulta en 4/36 de `test` y 0/26 de desarrollo (−2 aciertos de 33 con BM25) | Sí, la pasada 2 lo concreta | C1: limpieza conservadora, con tests de las clases de fallo. |
| Atajo del criterio | 40/42 citas con CR; veredicto = consecuencia orientativa; el CR era el correcto en 15/20 (desarrollo) y 6/22 (`test`) | 20/20 en desarrollo y 20/22 en `test` copian el veredicto del CR; desarrollo escrito desde los CR | Sí | C2: exigir una `cita_hechos` literal de la reclamación. |
| Admisibilidad y abstención | 8 de 22 fallos son falta de abstención; `reclamado_previamente_a_la_entidad` y `datos_faltantes` se extraen y no se usan | Igual; trampas de inadmisión y cobertura fuera de los CR (LCCI 0/7) | Sí | C3: reglas de inadmisión sobre campos ya extraídos (ECC/2502/2012 art. 7 y 10). |
| Etiquetas dudosas | 2 dudosas + 2 ambiguas (4 casos, ~0,05) | 5 marcadas (T-14, T-15, T-21, T-25, T-29); excluirlas da 0,419 | Parcial | Siguen sin validar: pendiente de revisión humana (`docs/pendiente-unai.md`). |
| Qué es `test` ahora | Consumido: no sirve para ajustar | Igual | Sí | `test` solo como referencia; las decisiones usan desarrollo; se crea `test2`. |

Discrepancia metodológica: la pasada 1 aplicó una estandarización (H1) y Kitagawa (H4); la
pasada 2 usó contrafactuales y una réplica exacta de BM25. Los repartos de la brecha no son
aditivos en ninguna; solo las cifras de base (n, casos, aciertos) son firmes.

## Investigación

| Tema | Pasada 1 (briefing directo, sin paso de prompt) | Pasada 2 (método de tres pasos) | Qué se decidió y por qué |
|---|---|---|---|
| Evidencia directa de esta pila | Ninguna; estudio portugués indirecto | Ninguna; MIRACL-es y fine-tunes sin base | Sin cifras prometidas: todo se mide aquí. |
| Cuello de botella | Recuperación (hit@5) | Recuperación; además, un 7B usa mal el contexto | Se corrige la consulta (C1) antes de tocar el modelo. |
| Citas | Verificación posterior; efecto grande pero autoevaluado | Verificación determinista | Ya existía la verificación literal; se añade la de hechos (C2). |
| Abstención | Umbral del reranker + margen, calibrado aparte | Score gap, calibrado en un conjunto distinto | Hoja de ruta: no existe conjunto de calibración independiente. |
| Reescritura de consulta | Prioridad 1 | Prioridad 4; REDUJO la abstención correcta en un benchmark de abstención | Hoja de ruta: la evidencia es contradictoria. |
| Contextualización de chunks | Solo en hoja de ruta | Prioridad 2 (−35 a −67 % de fallos en otros dominios) | Hoja de ruta: exige reindexar y cambia todos los ids de la métrica. |
| Modelo 14B | Probar Qwen3-14B Q4 | No priorizada | Hoja de ruta: exige descarga. |
| Self-consistency | Solo si sobra latencia | No priorizada | Hoja de ruta: multiplica la latencia. |
| Calidad de las fuentes | Preprints, varios por fragmento | Más extensa; marca sesgos de la literatura | Ninguna cifra externa se usa como objetivo. |

## Diseño

| Tema | Pasada 1 | Pasada 2 | Qué se decidió y por qué |
|---|---|---|---|
| Conjunto nuevo | Nuevo desarrollo independiente, escrito sin leer `criterios.yaml`, validado por Unai | `test2` escrito por personas ajenas, etiquetado después por otras, 80 casos, custodia fuera del repo | Se construyó `test2` con 41 casos de Claude y doble pase ciego (κ = 0,90); la versión humana queda pendiente. |
| Tamaño | Ampliar | Suelo 60, recomendado 80 | 41: con n=41 sin emparejar solo se detectan diferencias de unos 25-30 puntos; emparejando los mismos casos, de unos 17-20 puntos si entre el 15 y el 20 % de los casos cambia de veredicto (suposición mía, no medida). |
| Métrica de cita/recuperación | CR aceptado si sus artículos incluyen el esperado | Cita v2 con definición formal y control «siempre abstenerse» | Se implementa la v2 y la cita de extremo a extremo; el control trivial queda en la hoja de ruta. |
| Resistencia a inyección | Fijar el contrato gold/diseño | Definición operativa con `payload`, canarios y falsas alarmas | Propiedad general (veredicto esperado o abstención) más falsas alarmas del detector; sin canarios (necesitan casos nuevos). |
| Abstención por umbral | Curva cobertura-riesgo en el desarrollo nuevo | Conjunto de calibración aparte (≥ 60), señales S1-S3, curva riesgo-cobertura | No se implementa: no hay calibración independiente. |
| Congelación | Hash y una sola medición | Textos y etiquetas congelados por separado, custodio, manifiesto, fe de erratas | Hash + guarda de remedición + fe de erratas; sin custodio externo (pendiente de Unai). |
| Consultas largas | No lo trató | Segmentar, no truncar a 600 | Implementado (máx. 3 segmentos por RRF). |
| Estadística | Wilson; ampliar n | McNemar exacto pareado, Holm, criterios de aceptación previos | Wilson con n por columna; el McNemar pareado no se calculó (ver README). |

## En una línea
Ambas pasadas concluyen que `test` ya no sirve para decidir, que parte de la brecha es medición
y parte es un sistema peor de lo que parecía, y que lo primero es un conjunto nuevo y una
consulta limpia correcta. Difieren en cuánto es real y en la prioridad de la reescritura de
consulta y de la contextualización, y esas se dejan fuera hasta tener datos para decidirlas.
