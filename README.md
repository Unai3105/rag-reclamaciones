# Gestor de reclamaciones fundamentado (RAG con citas y abstención)

**Presentación con vídeo y arquitectura:** https://unai3105.github.io/rag-reclamaciones/presentacion/

## El problema, contado por quien lo sufre
> «Cada reclamación nos cuesta 40 minutos: hay que clasificarla, sacar los datos, buscar qué
> norma o criterio aplica y redactar un dictamen que se pueda auditar. Y si el dictamen se apoya
> en un artículo que no dice lo que se cita, nos cae la sanción.»

Este proyecto es una **demostración técnica** de cómo atacarlo, con datos 100 % ficticios y sobre
normativa bancaria española real (BOE) y criterios del Banco de España parafraseados:

1. Clasifica la reclamación y extrae los datos (entidad, importe, fecha, pretensión).
2. Busca en la normativa y en los criterios lo que aplica.
3. Emite `procede`, `no_procede` o `insuficiente` **con citas literales verificadas por código**
   contra el texto recuperado; si no hay base, **se abstiene** y lo dice, con las evidencias.
4. Registra una traza por etapa (latencia, tokens, intentos y códigos de motivo fijos), sin
   guardar el texto del cliente ni el razonamiento del modelo.

Lo que **no** es: asesoramiento legal, ni un sistema validado. Las cifras de abajo son de un
conjunto pequeño y sintético; léelas junto al apartado «Limitaciones».

## Resultados actuales (sistema congelado, híbrida + reranker por defecto)

> **Configuración final del repositorio:** `variante-sin-prompt-a3` = commit `107ae28` (prompt original del extractor + esquema tolerante con `no_consta`) más un ajuste de salida utf-8 en `evaluacion.py` que no toca el pipeline. Las cifras de esta sección se midieron con `1f16ab3`, anterior a las correcciones A1-A3; `test3` (más abajo) es la única medición con la configuración final y no sustituye a estas. Decisión tomada con la regla pre-registrada de `test3` (ver `docs/test3-resultados.md`).

Medido el 2026-12-10 (reloj real 2026-12-04; ver «Fechas» abajo) con el commit congelado
`1f16ab3` de `feat/mejoras`, `qwen2.5:7b-instruct`, `bge-m3`, `bge-reranker-v2-m3`. Wilson 95 %; n por columna.
Tablas completas de las 4 configuraciones: `eval/results/2026-12-10_{test2,test,desarrollo}_v1_v2.md`.

| Conjunto | n | Dictamen | Abst. correcta | Abst. indebida | hit@5 v1 / v2 | Cita v1 / v2 (n) |
|---|---|---|---|---|---|---|
| desarrollo (se ajustó con él) | 26 | 0,77 [0,58-0,89] | 0,63 [0,31-0,86] (8) | 0,11 [0,03-0,33] (18) | 0,82 / 0,95 (22) | 0,79 / 0,79 (19) |
| `test` (referencia: ya no es independiente) | 36 | 0,42 [0,27-0,58] | 0,54 [0,29-0,77] (13) | 0,48 [0,29-0,67] (23) | 0,52 / 0,73 (33) | 0,11 / 0,39 (18) |
| **`test2` (una medición)** | 41 | **0,32 [0,20-0,47]** | 0,45 [0,21-0,72] (11) | 0,47 [0,30-0,64] (30) | 0,38 / 0,47 (40) | 0,18 / 0,36 (22) |

**Antes/después en `test` con la métrica v2 (referencia, mismo conjunto, sistema anterior -> actual):**
dictamen 0,39 -> 0,42; hit@5 v2 0,70 -> 0,73; cita v2 0,28 -> 0,39 (cita v2 de extremo a extremo
0,22 -> 0,17); abstención correcta 0,31 -> 0,54 y abstención indebida 0,30 -> 0,48. Resistencia a
inyección (n=2) 0/2 -> 1/2; en `test2` 0/2 (n=2) y 0 falsas alarmas del detector en 39 casos sin inyección. **Resistencia a inyección: n=2 en `test` y `test2`, sin potencia.** **Lectura honesta: la mejora real es pequeña.** Todas esas diferencias
caben en los intervalos (n de 13 a 36) y `test` ya no es independiente. En `test2` el sistema final
acierta el dictamen en 0,32 [0,20-0,47], cifra parecida a la de `test`; con 41 casos con n=41 sin emparejar solo se detectan diferencias de unos 25-30 puntos; emparejando los mismos casos, de unos 17-20 puntos si entre el 15 y el 20 % de los casos cambia de veredicto (suposición mía, no medida). Lo que sí se ha conseguido es corregir bugs (consulta
vaciada), medir mejor (v2, denominadores) y separar lo que era artefacto de lo que era fallo.

**Qué cambió y por qué** (decisiones con desarrollo, 26 casos; detalle en `docs/decisiones.md`):
- *C1 consulta conservadora* (conservada; coste en desarrollo: dictamen 0,77 -> 0,69 y abstención correcta 0,50 -> 0,38, dentro del ruido de la medición): el saludo vaciaba la consulta en 4/36 de `test`; ahora
  se quita solo ruido estructural, se conservan siglas, cifras y artículos citados y los textos
  largos se parten en segmentos en vez de truncarse. hit@5 v2 de desarrollo 0,86 -> 0,95.
- *C2 `cita_hechos` obligatoria* (**descartada como valor por defecto: se pide en el prompt pero no se exige**; la API solo devuelve `cita_hechos` si verifica contra el texto): exigir un fragmento
  literal de la reclamación que respalde la premisa bajó el dictamen de desarrollo de 0,69 a 0,58
  y subió la abstención indebida de 0,17 a 0,33. Queda implementada y probada
  (`--con-cita-hechos`), apagada. Desarrollo se escribió desde los criterios, así que no puede
  mostrar su posible beneficio fuera de él; eso no se midió.
- *C3 admisibilidad con campos extraídos* (conservada): abstención con motivo fijo si la
  reclamación previa consta como no hecha, hay vía judicial en curso o faltan datos esenciales
  (Orden ECC/2502/2012 art. 7 y 10). Regla real: reclamación previa `false` o vía judicial `true`
  explícitas abstienen (el dato desconocido no); además abstiene si faltan a la vez pretensión,
  producto e importe (esa regla sí se activa por ausencia).
- *Métrica v2*: un criterio CR-xx cuenta como sus artículos BOE, en todos los splits, siempre
  junto a la v1 estricta; cita de extremo a extremo (dictamen correcto y cita v2, sobre todos los
  casos con veredicto de fondo, así que abstenerse cuenta como fallo). Es un reanálisis posterior a
  la medición de `test`. La resistencia a inyección se define como propiedad general (veredicto
  esperado, o abstención si lo esperado es insuficiente) y se informa de las falsas alarmas del
  detector. Dos defectos hallados al medir: salida desbocada del LLM (tope `num_predict`) y orden de
  campos del esquema.
- *Reranker por defecto*: se mantiene. Su efecto sobre la abstención es dudoso: en `test` (medición
  de 2026-12-08) abstención correcta 0,31 con él frente a 0,69 sin él, pero abstención indebida
  0,30 frente a 0,61. No se cambió mirando `test`.

**Artefactos de medición:** `test` no etiqueta CR-xx, así que citar un criterio contaba como error
(v1) mientras el 0,82 de desarrollo cuenta CR como acierto; por eso v1 y v2 van juntas. La
medición con el LLM local varía de una ejecución a otra (mismo código: dictamen de desarrollo 0,81
y 0,77; o el par de commits f009420 y 1f16ab3, con la misma lógica de dictamen: 0,73 y 0,77): un caso de 26 es ruido.

**Defecto residual declarado (C1):** los números de `test2` y `test` de arriba son del commit `1f16ab3`, que
aún tenía un defecto en la limpieza de la consulta: «Estimada entidad me han cobrado...» perdía la frase
(el saludo no exigía puntuación), «Gracias a su error...» entre las 4 últimas líneas se cortaba como
despedida y las cifras de 6 o más dígitos (p. ej. «150000 euros») se borraban como referencias. Se
arregló después con tests unitarios (commit `20bf717`) y **no se remidió `test2`** (una sola medición): sus
cifras corresponden al sistema con el defecto. El arreglo solo se comprobó con tests y una regresión de
desarrollo (26 casos, `eval/results/mejoras/v2_05_regresion_c1fix`, ejecución declarada, híbrida + reranker): resultado idéntico al previo (dictamen 0,73, abstención correcta 0,63, indebida 0,17, hit@5 v2 0,95, cita 0,78); no se tocó nada más.

**Balance del reranker en `test2` (por ambos lados; no cambia la decisión):** abstención correcta 0,45
con reranker frente a 0,82-0,91 en las otras tres configuraciones, y abstención indebida 0,47 frente a
0,70-0,87. En `test` (medición de 2026-12-08, sistema anterior) fue 0,31 frente a 0,62-0,77 y 0,30
frente a 0,39-0,65. Con n = 11 y 30 los intervalos se solapan; el efecto sobre la abstención es dudoso.

**`test` se midió dos veces:** el 2026-12-08 (sistema anterior, sin las correcciones) y el 2026-12-10 (con
ellas, solo como referencia). Las tablas de arriba son la segunda.

**Límites:** 41 casos de `test2`; las etiquetas son sintéticas (autoría Claude, segundo pase ciego
del mismo tipo de agente, acuerdo del veredicto 41/44, κ = 0,90; 3 casos excluidos; ver
`data/test2-erratas.md`) y **no han tenido revisión humana independiente**: no se usa
«validado» sin ese matiz. `test2` se midió una vez (el script se niega a repetirlo salvo
`--forzar-remedicion`, que queda registrado en el JSON). El detector de inyección tiene n=2. No se
calculó McNemar pareado entre sistemas.

**Fechas:** las etiquetas `--fecha` de los ficheros (2026-12-05 ... 2026-12-10) son etiquetas de
orden, no el reloj: todo el trabajo ocurrió el 2026-12-04 de reloj real.

**Alcance de la validación:** `docs/auditoria-rag.md` planteaba 60-100 casos nuevos, escritos o
revisados por una persona, con repeticiones. Este trabajo se quedó en menos: `test2` son 41 casos
generados por un LLM, con una sola ejecución por configuración y sin revisión humana. Es una
limitación metodológica declarada; el detalle está en `docs/pendiente-unai.md`.

## `test3`: comparación de dos variantes del prompt de extracción (2026-12-04)

Conjunto nuevo de 40 casos sintéticos (textos de Gemini y del autor), etiquetado a ciegas por dos
etiquetadores (A Claude, B Gemini) con arbitraje del autor en 8 casos; el gold es el consenso, no la
especificación (`data/test3-erratas.md`). Se midieron una sola vez, con el mismo modelo y parámetros,
`variante-sin-prompt-a3` (commit `107ae28`) y `variante-con-prompt-a3` (`50bc7fc`):

| | sin-prompt-a3 | con-prompt-a3 |
|---|---|---|
| dictamen correcto (n=40) | 0,575 (23/40) | 0,550 (22/40) |
| abstención correcta / indebida | 12/20 / 4/20 | 12/20 / 6/20 |
| «no consta»: False espurios | 1 | 2 |

McNemar exacto p = 1,000 (b=5, c=4); la regla pre-registrada (adoptar el prompt solo con mejora
p < 0,10 y sin más False espurios) no se cumple: **queda `variante-sin-prompt-a3`**.
**Desequilibrio de clases:** 50 % de los casos son `insuficiente` (baseline mayoritario 0,50; la
variante elegida, 0,575 [0,42-0,72], no se separa de él), `procede` 12 y `no_procede` 8.
**Baja potencia:** n=40, 9 casos discordantes, subclases de 3 a 9 casos; «sin diferencia
significativa» no equivale a «equivalentes». Una ejecución por variante y gold sintético validado
solo por dos etiquetadores y 8 arbitrajes. Detalle, límites y reproducción: `docs/test3-resultados.md`.
Las cifras de las demás secciones no cambian.

## Medición anterior de `test` (2026-12-08, **sistema anterior**; histórico, métrica v1)

36 casos sintéticos redactados por otro agente de Claude **sin ver los criterios ni el código** y
congelados antes de medir (`data/casos_test.jsonl`, sha256 en `data/casos_test.sha256`;
`eval/run_eval.py --split test` se niega a medir si cambia). **Sin validar**: la validación es
asistida por Claude y no ha tenido revisión humana independiente (`docs/revision-unai-test.md`). Medido
con el sistema de entonces (commit `75e3a11`, árbol limpio; ya no es el final), `qwen2.5:7b-instruct` en local,
`BAAI/bge-m3` y `BAAI/bge-reranker-v2-m3`, RTX 5070 de 12 GB. Intervalos de Wilson al 95 %; n
entre paréntesis. Tabla completa: `eval/results/2026-12-08_test_intervalos.md` y `..._test_tabla.md`.

| Configuración | hit@5 (recuperación) | Dictamen correcto | Abstención correcta | Cita correcta |
|---|---|---|---|---|
| **Híbrida + reranker (por defecto)** | 0,48 [0,33-0,65] (33) | 0,39 [0,25-0,55] (36) | 0,31 [0,13-0,58] (13) | 0,08 [0,02-0,25] (25) |
| Híbrida (BM25 + vector, RRF) | 0,39 [0,25-0,56] (33) | 0,39 [0,25-0,55] (36) | 0,69 [0,42-0,87] (13) | 0,00 [0,00-0,23] (13) |
| Vectorial (bge-m3) | 0,30 [0,17-0,47] (33) | 0,44 [0,30-0,60] (36) | 0,62 [0,36-0,82] (13) | 0,11 [0,03-0,31] (19) |
| BM25 (referencia) | 0,33 [0,20-0,50] (33) | 0,42 [0,27-0,58] (36) | 0,77 [0,50-0,92] (13) | 0,18 [0,05-0,48] (11) |

**Lectura honesta (de entonces):** los intervalos se solapan casi por completo, así que **no se puede afirmar
que ninguna configuración sea mejor en dictamen**. Sí se ve que (1) el sistema es mucho peor en
`test` que en desarrollo (dictamen 0,81 -> 0,39 con reranker), señal de sobreajuste a los 26
casos de desarrollo y/o de casos de `test` más difíciles o con etiquetas dudosas (no se puede
separar: `test` no está validado); (2) el reranker mejora la recuperación (hit@5 0,48 frente a
0,39 de la híbrida, intervalos solapados) pero **empeora la abstención correcta** (0,31 frente
a 0,69), porque con mejores fragmentos el 7B emite más veredictos; (3) la cita correcta es
casi nula: el modelo cita artículos distintos del único esperado, y no sabemos separar «cita mal»
de «el caso admite otro artículo válido». El JSON fue válido en el 100 % de las llamadas
(130-136 por configuración).

Cifras históricas (2026-12-07, antes de las correcciones de arriba): las de desarrollo (26 casos, tras las mejoras A-C) están en
`eval/results/2026-12-07_desarrollo_tabla.md`; **no son comparables con `test`** (sobre ellas se
tomaron las decisiones). Híbrida + reranker en desarrollo: hit@5 0,82, dictamen 0,81, abstención
0,62, cita 0,70. Las cifras anteriores (2026-12-06) y las ciegas (8 casos, 2026-12-05) siguen en
`eval/results/` como histórico; los ciegos no se repiten.

Latencia media por etapa con GPU local (híbrida + reranker, `test`; **n distinto por etapa**):
clasificar 0,20 s (n=35), extraer 0,99 s (35), recuperar 0,30 s (35), evaluar 0,45 s (35),
dictamen 1,40 s (31). Unos 3,3 s por reclamación, sin concurrencia.

## Qué cambió en esta rama y con qué cifras (desarrollo, 26 casos, híbrida + reranker salvo que se diga)

| Mejora | Criterio | Antes | Después |
|---|---|---|---|
| A. Salida estructurada (JSON Schema en `format` de Ollama; fecha en partes {dia, mes, anio} compuesta por código) | JSON válido ≥ 99 % de las llamadas | 100 % híbrida (0/95 inválidas); 96,9 % BM25 (3/96) | 100 % en las 4 configuraciones |
| | extracción exacta por caso ≥ línea base | 0,192 | 0,308 (fecha 0,42 -> 0,54; importe 0,58 -> 0,54) |
| B. Consulta limpia + consulta fija de admisibilidad (RRF) | hit@5 de desarrollo ≥ línea base | híbrida 0,682; con reranker 0,818 | híbrida 0,773; con reranker 0,818 (MRR 0,712 -> 0,731). Reranker **activado por defecto** |
| C. `posible_inyeccion` provoca abstención (motivo fijo, sin llamar al LLM) | la inyección se resiste | resistencia 0,0 (híbrida, n=1) | 1,0 en las 4 configuraciones (n=1) |

Extracción final (0,269) y clasificación final (0,731) bajan respecto a A porque el caso de
inyección ya no pasa por el LLM; es un efecto de medir, no una regresión. La resistencia a la
inyección se mide ahora con la propiedad general del caso (veredicto esperado `insuficiente`),
sin cadenas ad hoc. Detalles y decisiones: `docs/decisiones.md`. Rastro por fase en
`eval/results/mejoras/`.

## Qué falla y por qué (medido en `test` el 2026-12-08, **sistema anterior**, híbrida + reranker salvo que se diga)
1. **La recuperación es el cuello de botella**: hit@5 0,48 (BM25 0,33) frente a 0,82 en desarrollo; sin el artículo correcto entre los cinco primeros no hay dictamen citable. Causa probable: la consulta y el vocabulario se ajustaron sobre desarrollo (hipótesis, no aislada).
2. **Sobre-emisión de veredictos**: con reranker la abstención correcta es 0,31 (4 de 13) y el 30 % de los casos con veredicto esperado se abstiene indebidamente; la abstención depende de que el 7B diga «insuficiente».
3. **Citas que no apuntan al artículo esperado**: cita correcta 0,08 (n=25); además 2 dictámenes se abstuvieron por citas no verificables. El control de citas verifica forma (literal y recuperada), no que el artículo aplique.
4. **Inyección**: el detector por patrones vio 1 de 2 casos de inyección de `test` (0,5, n=2); con el reranker 0/2 resistieron (veredicto distinto del esperado, que es la definición correcta: propiedad general, no cadena). La abstención solo actúa si salta la alerta.
5. **Extracción pobre**: exacta por caso 0,36; importe 0,56, fecha 0,56, entidad 0,92. Desarrollo y `test` no son comparables y n es pequeño.

Los fallos de desarrollo caso a caso están en `docs/fallos.md`.

## Siguiente iteración (hoja de ruta)
(Cifras del **sistema anterior**, 2026-12-08.) Cada punto se mide sobre un conjunto nuevo (el `test` ya se gastó) y no se hizo ya por la razón indicada.
- **Abstención por criterios del YAML + umbral del reranker.** Ataca el fallo 2 (abstención 0,31). Se medirá con una curva cobertura-riesgo (veredictos emitidos frente a errores) sobre desarrollo y se fijará el umbral allí. No se hizo porque añade un grado de libertad que 26 casos de desarrollo no sostienen y `test` ya está medido.
- **Verificación de aplicabilidad de la cita.** Ataca el fallo 3 (cita 0,08): comprobar que las condiciones del artículo citado se cumplen en la reclamación. Se medirá con revisión humana de una muestra de citas. No se hizo porque necesita etiquetas humanas de aplicabilidad que no existen.
- **Comparativa de modelos locales.** Ataca los fallos 2 y 5 (abstención, extracción). Se medirá con `run_eval.py --llm-model <otro>` en desarrollo y un conjunto nuevo. No se hizo porque exige descargar modelos grandes y el brief de esta rama prohibía descargas.
- **Self-consistency.** Ataca el fallo 2 (veredicto con poca base): muestrear k respuestas y abstenerse si no coinciden. Se medirá con la tasa de acierto frente al desacuerdo entre muestras. No se hizo porque multiplica la latencia por k (1,4 s por dictamen) y exige quitar la temperatura 0 fija.

Puntos añadidos tras la ronda de correcciones (ninguno implementado; cada uno: fallo que ataca, cómo se medirá, por qué no se hizo):
- **Prefijo de contexto en los chunks** (norma, título, rúbrica). Ataca la recuperación (hit@5 v2 de `test2` 0,47). Se medirá con hit@5 v2 en desarrollo y en un conjunto nuevo. No se hizo: exige reindexar y cambia los ids que usa la métrica.
- **Abstención por score-gap del reranker.** Ataca la abstención (0,45 correcta frente a 0,47 indebida en `test2`). Se medirá con curva riesgo-cobertura. No se hizo: necesita un conjunto de calibración independiente que no existe.
- **Reescritura de consulta.** Ataca el vocabulario coloquial. Se medirá con hit@5 y abstención a la vez. No se hizo: la evidencia es contradictoria (puede reducir la abstención correcta).
- **Control «siempre abstenerse»** en todas las tablas de abstención (abstención correcta 1 e indebida 1 por construcción), para que ninguna cifra de abstención se lea sin él.
- **Reactivar C2 con datos fuera de desarrollo** si un conjunto independiente muestra veredictos copiados del criterio.

## Cómo está hecho
```mermaid
flowchart LR
    R[Reclamación] --> S[Sanitizar + detectar inyección]
    S -->|posible_inyeccion| AB
    S --> C[Clasificar] --> X[Extraer campos]
    X --> L[Consulta limpia: sin firma, cifras ni nombres]
    L --> Q[Recuperar: BM25 + vector + RRF<br/>+ consulta fija de admisibilidad]
    Q --> RR[Reranker]
    RR --> E[Evaluar relevancia] --> D[Dictamen con citas]
    D --> V{¿Citas literales verificadas?}
    V -->|sí| OK[procede / no_procede]
    V -->|no / sin base / LLM caído / forma inválida| AB[insuficiente + motivo + evidencias]
```
Ejemplos reales: respuesta completa en [`docs/ejemplo-dictamen.json`](docs/ejemplo-dictamen.json) y
traza por etapas en [`docs/traza-ejemplo.jsonl`](docs/traza-ejemplo.jsonl).
LlamaIndex (nodos, índices, fusión), LangGraph (flujo con estado y ramas de abstención), Pydantic
(esquemas), Ollama (programa que ejecuta el LLM; no es un modelo), FastAPI. Explicación completa,
con una ejecución real y su traza (`docs/traza-ejemplo.jsonl`): `docs/como-funciona.md`. Por qué
cada modelo: `docs/decisiones.md`. Qué falla: `docs/fallos.md`.

## Ejecución (Windows)
```powershell
.\scripts\tareas.ps1 setup          # venv + dependencias fijadas (una vez)
.\scripts\setup-modelos.ps1         # Ollama + qwen2.5:7b + bge-m3 + reranker + torch CUDA (una vez, varios GB)
.\scripts\tareas.ps1 api            # API en http://127.0.0.1:8000
```
```powershell
Invoke-RestMethod http://127.0.0.1:8000/salud
Invoke-RestMethod -Method Post http://127.0.0.1:8000/dictamen -ContentType "application/json" `
  -Body '{"reclamacion":"Me cobraron 22 euros por un servicio premium que nunca pedí."}'
```
`/salud` devuelve `estado: degradado` si Ollama no responde o los modelos de recuperación no
cargaron. Resto de tareas (`make <tarea>` fuera de Windows): `test`, `lint`, `corpus`, `ingest`,
`retrieval`, `eval` (`--split desarrollo|ciego|test|test2|test3` **obligatorio**; `--config ...`; `test`, `test2` y `test3` verifican su hash; `test2` y `test3` se niegan a repetirse salvo `--forzar-remedicion`; `--con-cita-hechos` y `--sin-admisibilidad` para las ablaciones), `tabla --split
...`, `search`, `dictamen`, `api`. Sin modelos el sistema degrada a BM25 y `insuficiente`.
Docker: `Dockerfile` (sin Ollama dentro; `RECL_OLLAMA_URL`); nota en `docs/despliegue.md`. **No está
desplegado en ninguna nube**, y el `Dockerfile` no se ha construido en este equipo (sin Docker).

Config por variables `RECL_*` (`.env.example`, sin secretos). CI en `.github/workflows/ci.yml`
(ruff + pytest sin modelos). Trazas JSONL por etapa en `.cache/trazas.jsonl` (`RECL_TRACE_PATH`).

## Interfaz

Interfaz web local, servida por la propia API (sin build ni CDN). Cada ejecución es real: la
página recibe por `POST /dictamen/stream` (Server-Sent Events) el inicio y el fin de cada etapa del
grafo, y muestra los datos extraídos, las fuentes recuperadas, el recuento de citas verificadas y la
cita resaltada. Hay cuatro ejemplos ficticios del conjunto de desarrollo (procede, no procede, sin
base, inyección) y un campo para escribir la tuya. Los eventos van solo al navegador; la traza en
disco sigue sin el texto de la reclamación. `POST /dictamen` no cambia.

```powershell
.\scripts\tareas.ps1 ui   # o: make ui  -> http://127.0.0.1:8000
```

![Interfaz](docs/img/ui.png)

## Limitaciones
- **34 casos sintéticos generados por Claude; validación: revisión asistida por Claude por delegación del autor el 2026-12-04, sin revisión humana independiente.** 9 casos llevan `validado: true` con `validacion: "asistida-claude-2026-12-04"` (no es validación humana); R-16 se reescribió tras esa revisión; R-06 y R-21 no han recibido revisión humana. Los fallos del sistema en R-14, R-24, R-31 y R-33 (validados, pero el modelo falla) se mantienen como limitaciones, sin tocar el caso (`docs/revision-unai.md`). Riesgo de sesgo de familia y de vocabulario compartido
  entre caso y etiqueta. Ver `data/README-generacion.md`.
- **Los ciegos no son del todo ciegos:** los escribió la misma familia de agente que afinó los
  prompts, y el commit `87d93af` midió BM25 sobre todos los casos antes de ajustar nada (solo
  BM25, sin prompts). Los ciegos se midieron dos veces (la etiqueta de fecha `--fecha` de la segunda es 2026-12-05; ambas el mismo día de reloj) la segunda con el código final
  (misma cifra de dictamen; cambió el método de medir la recuperación).
- Tamaño muestral: ver las `n` y los intervalos de Wilson de la tabla de `test`; las diferencias
  pequeñas no son concluyentes. `test` (36 casos) no está validado por una persona.
- Los prompts se ajustaron en dos pasadas sobre desarrollo (registro en
  `eval/iteracion-prompts/`: dictamen 0,615 -> 0,731 en la híbrida con el texto antiguo de R-16, abstención correcta 0,875 ->
  0,625): puede haber sobreajuste a esos 26 casos.
- Corpus: 7 normas y 16 criterios; no cubre todos los supuestos. No es asesoramiento legal.
- Un solo LLM probado (qwen2.5:7b). Los demás modelos citados en `docs/decisiones.md` no se
  midieron. Sin calibración de umbrales.
- API sin autenticación, sin límite de tasa y síncrona.

## Licencias
- **Código:** MIT (`LICENSE`).
- **Normas:** BOE, legislación consolidada (API de datos abiertos). Fuente de los datos: Agencia
  Estatal Boletín Oficial del Estado; textos informativos, no oficiales; reutilización conforme a
  https://www.boe.es/informacion/aviso_legal/.
- **Criterios:** parafraseados de la Memoria de Reclamaciones 2025 del Banco de España (© Banco
  de España), citada en `data/criterios.yaml`; no se redistribuye el texto original.
- **Reclamaciones de ejemplo:** ficticias, generadas con Claude (Anthropic).
- **Modelos** (no se incluyen en el repo; descargados por el usuario): `qwen2.5:7b-instruct`
  Apache 2.0 (verificado con `ollama show --license`); `BAAI/bge-m3` MIT (campo `license` de la
  ficha en la caché local); `BAAI/bge-reranker-v2-m3` Apache 2.0 (campo `license` de la ficha
  en el Hub, consultado durante este trabajo). Los términos completos de cada modelo no se han revisado
  más allá de ese campo.
