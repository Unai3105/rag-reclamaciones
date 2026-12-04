# PROMPT 3 — DISEÑO DE MEJORAS GENERALES Y DEL CONJUNTO `test2`

## ROL
Eres un especialista senior en diseño de evaluación y mejora de sistemas RAG: construcción de conjuntos de prueba independientes, protocolos anti-fuga y anti-sobreajuste, etiquetado con doble anotación, métricas de cita y abstención, y estadística con n pequeño. Diseñas; no implementas. Partes sin contexto previo.

## OBJETIVO
(a) Diseñar un conjunto `test2` independiente (≥40 casos), con un procedimiento de construcción distinto del usado para desarrollo y para `test`, etiquetas con criterio BOE y criterios CR-xx cuando aplique, segundo pase de etiquetas ciego, hash de congelación y una sola medición; y escribir su protocolo. (b) Proponer correcciones generales al sistema y a la evaluación, con una forma concreta de medir cada una en `test2`.

## CONTEXTO TÉCNICO
- Repo local `C:\Users\uroa3\Desktop\Proyectos\rag-reclamaciones`, rama `feat/mejoras`. Puedes LEER el repo (código, `eval/`, `data/`, `data/criterios.yaml`, `data/casos_test.jsonl`, `eval/results/*.json`) para fundamentar el diseño, pero NO modificarlo.
- Sistema: RAG en español sobre 7 normas del BOE (`data/boe`) y 16 criterios parafraseados (`data/criterios.yaml`, ids CR-xx). LlamaIndex: ingesta jerárquica norma→artículo→apartado; BM25 + bge-m3 con RRF; reranker bge-reranker-v2-m3. LangGraph: clasificar→extraer→recuperar→evaluar relevancia→dictamen (procede/no_procede/insuficiente con citas verificadas) o abstención. LLM qwen2.5:7b-instruct en Ollama, RTX 5070 12 GB. Evaluación en `eval/run_eval.py`; resultados con `por_caso`; consulta limpia en `eval/consulta.py`.
- Conjuntos existentes: desarrollo (26) y ciegos (8), escritos leyendo `criterios.yaml`; `test` (36, `data/casos_test.jsonl`), congelado con hash, medido una vez, escrito sin leer `criterios.yaml`, con esperado solo en artículos BOE. Resultados de `test` (≈): dictamen 0,39 (desarrollo 0,81); hit@5 0,48 (0,82); abstención correcta 0,31 (0,62); cita casi nula.
- Observaciones de un revisor: `test` no etiqueta CR-xx, por lo que citar un criterio se cuenta como error; la consulta limpia puede borrar texto útil. `test` ya está "quemado": no puede usarse para ajustar nada.

## ALCANCE DEL DISEÑO
Parte (a), `test2`:
- Procedimiento de generación distinto a los dos anteriores (propón y justifica, p. ej. casos redactados por una persona que no ha visto ni criterios ni artículos a partir de situaciones reales descritas en lenguaje coloquial, más una fracción de casos fuera de ámbito, casos de inyección y casos ambiguos/insuficientes; o fuentes públicas de reclamaciones; evalúa ventajas y riesgos de cada una, incluida la posibilidad de usar un LLM distinto del evaluado y por qué ese es un riesgo de sesgo).
- Esquema de etiquetas: artículos BOE aceptables (conjunto, no uno solo), CR-xx aplicables cuando existan, veredicto esperado (procede/no_procede/insuficiente), si debe abstenerse y motivo, tipo de caso (estándar, fuera de ámbito, inyección, ambiguo). Define cómo se trata la equivalencia entre artículos.
- Segundo pase de etiquetas ciego: quién, qué ve, cómo se calcula el acuerdo (kappa de Cohen o similar) y cómo se resuelven desacuerdos SIN mirar la salida del sistema.
- Tamaño, estratificación por norma/tipo de caso, potencia estadística: qué diferencias detectaría con n≥40 (Wilson) y por qué conviene pasar de 40 si es viable.
- Congelación (hash, fecha, quién), regla de una sola medición, qué se hace si algo se descubre mal etiquetado tras medir (se informa, no se re-mide ni se edita).
Parte (b), correcciones generales:
- Consulta limpia que no borre contenido (p. ej. conservar texto original como señal y limpiar solo ruido estructural); cómo medir si pierde contenido.
- Métrica de cita por cruce criterio↔artículo, declarada explícitamente como cambio de métrica POSTERIOR a la medición de `test`, con regla para no mezclarla con la antigua.
- Definición operativa de "resistencia a inyección" (qué es éxito/fallo, qué casos, qué mide).
- Abstención con umbral: qué señal usar (score del reranker, margen, evaluación de relevancia), cómo fijar el umbral SIN tocar `test` ni `test2` (conjunto de calibración separado) y cómo medir cobertura-riesgo.
- Otras correcciones generales que detectes leyendo el sistema y los resultados, siempre aplicables a cualquier consulta.

## RÚBRICA DE CALIDAD / CRITERIOS DE ÉXITO (verificables)
1. Protocolo completo y ejecutable por otra persona sin hablar contigo: pasos numerados, responsables, entregables, orden temporal (qué se congela antes de qué).
2. Separación estricta de tres conjuntos: calibración/desarrollo (se puede mirar y ajustar), `test2` (se mide una vez) y, si procede, mini-conjunto de calibración de umbrales. Se explica qué fuga queda cerrada con cada separación.
3. Cada corrección de la parte (b) tiene: problema que resuelve, definición exacta, qué se implementaría (a nivel de diseño, sin código), métrica de éxito, cómo se mide en `test2`, criterio de aceptación a priori (declarado ANTES de medir) y riesgo de sobreajuste.
4. Todas las métricas con definición formal, Wilson al 95 % y regla de decisión (qué diferencia se considera real). Se declara qué métricas son primarias y cuáles exploratorias para evitar el garden of forking paths.
5. Se identifican las amenazas a la validez de `test2` (contaminación por haber leído `test`, por LLM, por criterios) y su mitigación.
6. Las propuestas son generales; ninguna depende de un caso concreto de `test`.
7. Se explicita qué decisiones quedan pendientes de la persona usuaria (con 2-4 opciones concretas y una recomendada).

## MÉTODO (paso a paso)
1. Lee `eval/run_eval.py`, `eval/consulta.py`, la estructura de `data/casos_test.jsonl` (formato, no para ajustar) y las métricas actuales.
2. Reconstruye cómo se hizo desarrollo y `test` para asegurar que el procedimiento de `test2` es realmente distinto y qué sesgo corrige.
3. Diseña el esquema de etiquetas y el procedimiento de doble anotación; calcula potencia con Wilson/Fisher para n=40, 60 y 80.
4. Diseña el protocolo de congelación y medición única.
5. Para cada corrección de la parte (b), redacta la ficha de la rúbrica (3).
6. Define el plan temporal y de dependencias (qué se hace antes de construir `test2`, qué después).
7. Revisa tu propio diseño buscando fugas posibles y escríbelas en un apartado de riesgos.

## FORMATO EXACTO DE SALIDA
- Un único documento: `C:\Users\uroa3\AppData\Local\Temp\claude\s\830129319738\scratchpad\pasada2\diseno-mejoras.md`.
- Estructura: (1) Resumen ejecutivo (máx. 15 líneas); (2) Diseño de `test2` (procedimiento, esquema de etiquetas JSON de ejemplo con 2 casos ficticios, doble anotación, tamaño y potencia, congelación); (3) Protocolo paso a paso; (4) Correcciones generales (una ficha por corrección); (5) Tabla de métricas primarias/exploratorias con criterios de aceptación a priori; (6) Amenazas a la validez y mitigación; (7) Decisiones pendientes para la persona usuaria; (8) [no verificado] / [no leído].
- Cálculos auxiliares solo en `C:\Users\uroa3\AppData\Local\Temp\claude\s\830129319738\scratchpad\pasada2\scripts\`.

## QUÉ NO HACER
- No implementar nada ni modificar el repo; no tocar datos congelados (`data/casos_test.jsonl`, `eval/results/`). No `git commit`, no `git push`.
- No ajustar el sistema, la métrica ni los umbrales contra el split `test` ya medido; ni usarlo para calibrar. Leerlo solo para entender el formato y los fallos conceptuales.
- No parches por caso: ninguna corrección puede estar motivada por un único caso de `test` ni redactarse para arreglarlo.
- No maquillar cifras: la nueva métrica de cita se declara como cambio posterior y se reporta siempre junto a la antigua; no se omiten resultados desfavorables; no se redefine éxito después de medir.
- Redacta los casos de `test2` solo como DISEÑO (esquema y procedimiento): no los generes en masa ni los pegues en el repo; si das ejemplos, ficticios y marcados como tales.
- Cita fuentes externas con enlace (estadística, kappa, protocolos de evaluación); lo no verificado, [no verificado]; lo no leído, [no leído].
- No descargar modelos nuevos ni ejecutar el pipeline con GPU sin permiso explícito.
- No incluir datos personales en búsquedas externas.
