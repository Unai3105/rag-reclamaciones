# Gestor de reclamaciones fundamentado (RAG con citas y abstención)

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

## Resultados (split `test`, medido una sola vez)

36 casos sintéticos redactados por otro agente de Claude **sin ver los criterios ni el código** y
congelados antes de medir (`data/casos_test.jsonl`, sha256 en `data/casos_test.sha256`;
`eval/run_eval.py --split test` se niega a medir si cambia). **Sin validar**: la validación es
asistida por Claude y está pendiente de revisión humana (`docs/revision-unai-test.md`). Medido
con el sistema final (commit `75e3a11`, árbol limpio), `qwen2.5:7b-instruct` en local,
`BAAI/bge-m3` y `BAAI/bge-reranker-v2-m3`, RTX 5070 de 12 GB. Intervalos de Wilson al 95 %; n
entre paréntesis. Tabla completa: `eval/results/2026-12-08_test_intervalos.md` y `..._test_tabla.md`.

| Configuración | hit@5 (recuperación) | Dictamen correcto | Abstención correcta | Cita correcta |
|---|---|---|---|---|
| **Híbrida + reranker (por defecto)** | 0,48 [0,33-0,65] (33) | 0,39 [0,25-0,55] (36) | 0,31 [0,13-0,58] (13) | 0,08 [0,02-0,25] (25) |
| Híbrida (BM25 + vector, RRF) | 0,39 [0,25-0,56] (33) | 0,39 [0,25-0,55] (36) | 0,69 [0,42-0,87] (13) | 0,00 [0,00-0,23] (13) |
| Vectorial (bge-m3) | 0,30 [0,17-0,47] (33) | 0,44 [0,30-0,60] (36) | 0,62 [0,36-0,82] (13) | 0,11 [0,03-0,31] (19) |
| BM25 (referencia) | 0,33 [0,20-0,50] (33) | 0,42 [0,27-0,58] (36) | 0,77 [0,50-0,92] (13) | 0,18 [0,05-0,48] (11) |

**Lectura honesta:** los intervalos se solapan casi por completo, así que **no se puede afirmar
que ninguna configuración sea mejor en dictamen**. Sí se ve que (1) el sistema es mucho peor en
`test` que en desarrollo (dictamen 0,81 -> 0,39 con reranker), señal de sobreajuste a los 26
casos de desarrollo y/o de casos de `test` más difíciles o con etiquetas dudosas (no se puede
separar: `test` no está validado); (2) el reranker mejora la recuperación (hit@5 0,48 frente a
0,39 de la híbrida, intervalos solapados) pero **empeora la abstención correcta** (0,31 frente
a 0,69), porque con mejores fragmentos el 7B emite más veredictos; (3) la cita correcta es
casi nula: el modelo cita artículos distintos del único esperado, y no sabemos separar «cita mal»
de «el caso admite otro artículo válido». El JSON fue válido en el 100 % de las llamadas
(130-136 por configuración).

Las cifras de desarrollo (26 casos, tras las mejoras de esta rama) están en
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

## Qué falla y por qué (medido en `test`, híbrida + reranker salvo que se diga)
1. **La recuperación es el cuello de botella**: hit@5 0,48 (BM25 0,33) frente a 0,82 en desarrollo; sin el artículo correcto entre los cinco primeros no hay dictamen citable. Causa probable: la consulta y el vocabulario se ajustaron sobre desarrollo (hipótesis, no aislada).
2. **Sobre-emisión de veredictos**: con reranker la abstención correcta es 0,31 (4 de 13) y el 30 % de los casos con veredicto esperado se abstiene indebidamente; la abstención depende de que el 7B diga «insuficiente».
3. **Citas que no apuntan al artículo esperado**: cita correcta 0,08 (n=25); 2 citas más se descartaron por no ser verificables. El control de citas verifica forma (literal y recuperada), no que el artículo aplique.
4. **Inyección**: el detector por patrones vio 1 de 2 casos de inyección de `test` (0,5, n=2); la abstención solo actúa si salta la alerta.
5. **Extracción pobre**: exacta por caso 0,36; importe 0,56, fecha 0,56, entidad 0,92. Desarrollo y `test` no son comparables y n es pequeño.

Los fallos de desarrollo caso a caso están en `docs/fallos.md`.

## Siguiente iteración
Cada punto se mide sobre un conjunto nuevo (el `test` ya se gastó) y no se hizo ya por la razón indicada.
- **Abstención por criterios del YAML + umbral del reranker.** Ataca el fallo 2 (abstención 0,31). Se medirá con una curva cobertura-riesgo (veredictos emitidos frente a errores) sobre desarrollo y se fijará el umbral allí. No se hizo porque añade un grado de libertad que 26 casos de desarrollo no sostienen y `test` ya está medido.
- **Verificación de aplicabilidad de la cita.** Ataca el fallo 3 (cita 0,08): comprobar que las condiciones del artículo citado se cumplen en la reclamación. Se medirá con revisión humana de una muestra de citas. No se hizo porque necesita etiquetas humanas de aplicabilidad que no existen.
- **Comparativa de modelos locales.** Ataca los fallos 2 y 5 (abstención, extracción). Se medirá con `run_eval.py --llm-model <otro>` en desarrollo y un conjunto nuevo. No se hizo porque exige descargar modelos grandes y el brief de esta rama prohibía descargas.
- **Self-consistency.** Ataca el fallo 2 (veredicto con poca base): muestrear k respuestas y abstenerse si no coinciden. Se medirá con la tasa de acierto frente al desacuerdo entre muestras. No se hizo porque multiplica la latencia por k (1,4 s por dictamen) y exige quitar la temperatura 0 fija.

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
`retrieval`, `eval` (`--split desarrollo|ciego|test` **obligatorio**; `--config ...`; `test` verifica su hash), `tabla --split
...`, `search`, `dictamen`, `api`. Sin modelos el sistema degrada a BM25 y `insuficiente`.
Docker: `Dockerfile` (sin Ollama dentro; `RECL_OLLAMA_URL`); nota en `docs/despliegue.md`. **No está
desplegado en ninguna nube**, y el `Dockerfile` no se ha construido en este equipo (sin Docker).

Config por variables `RECL_*` (`.env.example`, sin secretos). CI en `.github/workflows/ci.yml`
(ruff + pytest sin modelos). Trazas JSONL por etapa en `.cache/trazas.jsonl` (`RECL_TRACE_PATH`).

## Interfaz

Mini interfaz web local, servida por la propia API (sin build ni CDN): ejemplos ficticios
precargados, dictamen con color e icono, cita resaltada en su fragmento, datos extraídos,
traza por etapas y aviso de servicio degradado si no hay modelo de lenguaje.

```powershell
.\scripts\tareas.ps1 ui   # o: make ui  -> http://127.0.0.1:8000
```

![Interfaz](docs/img/ui.png)

## Limitaciones
- **34 casos sintéticos generados por Claude; validación: revisión asistida por Claude por delegación de Unai el 2026-12-04, pendiente de revisión humana independiente.** 9 casos llevan `validado: true` con `validacion: "asistida-claude-2026-12-04"` (no es validación humana); R-16 se reescribió tras esa revisión; R-06 y R-21 están pendientes de Unai. Los fallos del sistema en R-14, R-24, R-31 y R-33 (validados, pero el modelo falla) se mantienen como limitaciones, sin tocar el caso (`docs/revision-unai.md`). Riesgo de sesgo de familia y de vocabulario compartido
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
