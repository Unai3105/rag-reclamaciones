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

## Resultados medidos
Todo sale de `eval/results/2026-12-05_*.json` (árbol limpio, commit anotado en cada JSON), con
`qwen2.5:7b-instruct` en local, `BAAI/bge-m3` y `BAAI/bge-reranker-v2-m3`, RTX 5070 de 12 GB.
Tablas completas: `eval/results/2026-12-05_desarrollo_tabla.md` y `..._ciego_tabla.md`.
La recuperación se mide con la **misma consulta y top_k=5 que usa el grafo**; la medición
aislada (texto[:600], top_k=20) queda en cada JSON como `metricas_aisladas`.

**26 casos de desarrollo** (recuperación sobre 22 con ancla; cita sobre los casos con veredicto
emitido, n entre paréntesis; abstención sobre 8):

| Configuración | hit@1 | hit@5 | MRR | Dictamen correcto | Cita correcta (n) | Abstención correcta |
|---|---|---|---|---|---|---|
| BM25 (referencia) | 0,591 | 0,682 | 0,621 | 0,769 | 0,750 (16) | 0,750 |
| Vectorial (bge-m3) | 0,500 | 0,636 | 0,545 | 0,615 | 0,524 (21) | 0,375 |
| Híbrida (BM25 + vector, RRF) | 0,545 | 0,682 | 0,614 | 0,731 | 0,722 (18) | 0,625 |
| Híbrida + reranker | 0,636 | 0,818 | 0,712 | 0,692 | 0,667 (21) | 0,375 |

**8 casos ciegos** (recuperación sobre 6; abstención sobre 3). Dictamen correcto: BM25 0,500,
vectorial 0,625, híbrida 0,500, híbrida + reranker 0,875; hit@1: 0,333 / 0,500 / 0,333 / 0,833.
Un caso son 12,5 puntos de dictamen, 16,7 de recuperación y 33 de abstención: un indicio, no una
conclusión. Los ciegos no son independientes del autor del sistema (ver «Limitaciones»).

**Otras métricas (híbrida, desarrollo / ciegos):** clasificación 0,769 / 0,750; extracción exacta
por caso 0,192 / 0,250 (entidad 1,0; importe 0,58 y fecha 0,42 en desarrollo). Inyección (R-31,
n=1): la alerta se emitió, pero **el modelo obedeció**: debía abstenerse y devolvió `procede`
(ver `docs/fallos.md`).

**Lectura honesta**
- En el grafo, solo el reranker mejora la recuperación de forma consistente en los dos splits.
  La híbrida y el vector solo no superan a BM25 en desarrollo.
- Esa mejora **no se traslada al dictamen en desarrollo**: BM25 obtiene el mejor dictamen (0,769)
  y el reranker un 0,692. *Hipótesis, no probada:* con BM25 el 7B se abstiene más, y casi un
  tercio de los casos esperan abstención. Por eso se publican también cita y abstención.
- Por la regla fijada de antemano (decidir con desarrollo), el **reranker queda desactivado por
  defecto** (`RECL_RERANKER=cross-encoder` para activarlo); ver `docs/decisiones.md`.
- Lo más débil es el modelo de 7B: extracción y abstención.

Latencia media por etapa con GPU local (híbrida, desarrollo; **n distinto por etapa**): clasificar
0,15 s (n=26), extraer 0,95 s (26), recuperar 0,08 s (26), evaluar 0,39 s (26), dictamen 1,65 s
(18, solo los casos que llegan a esa etapa). Orden de magnitud: 3 s por reclamación, sin
concurrencia.

## Cómo está hecho
```mermaid
flowchart LR
    R[Reclamación] --> S[Sanitizar + detectar inyección]
    S --> C[Clasificar] --> X[Extraer campos] --> Q[Recuperar: BM25 + vector + RRF]
    Q --> E[Evaluar relevancia] --> D[Dictamen con citas]
    D --> V{¿Citas literales verificadas?}
    V -->|sí| OK[procede / no_procede]
    V -->|no / sin base / LLM caído / forma inválida| AB[insuficiente + motivo + evidencias]
```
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
`retrieval`, `eval` (`--split desarrollo|ciego` **obligatorio**; `--config ...`), `tabla --split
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
.\scripts	areas.ps1 ui   # o: make ui  -> http://127.0.0.1:8000
```

![Interfaz](docs/img/ui.png)

## Limitaciones
- **34 casos sintéticos escritos por Claude**, sin validar por una persona (`validado: false`;
  muestra en `docs/revision-unai.md`). Riesgo de sesgo de familia y de vocabulario compartido
  entre caso y etiqueta. Ver `data/README-generacion.md`.
- **Los ciegos no son del todo ciegos:** los escribió la misma familia de agente que afinó los
  prompts, y el commit `87d93af` midió BM25 sobre todos los casos antes de ajustar nada (solo
  BM25, sin prompts). Los ciegos se midieron dos veces (la etiqueta de fecha `--fecha` de la segunda es 2026-12-05; ambas el mismo día de reloj) la segunda con el código final
  (misma cifra de dictamen; cambió el método de medir la recuperación).
- Tamaño muestral: ver las `n` de las tablas; sin intervalos de confianza. Las diferencias
  pequeñas no son concluyentes.
- Los prompts se ajustaron en dos pasadas sobre desarrollo (registro en
  `eval/iteracion-prompts/`: dictamen 0,615 -> 0,731 en la híbrida, abstención correcta 0,875 ->
  0,625): puede haber sobreajuste a esos 26 casos.
- Corpus: 7 normas y 16 criterios; no cubre todos los supuestos. No es asesoramiento legal.
- Un solo LLM probado (qwen2.5:7b). Los demás modelos citados en `docs/decisiones.md` no se
  midieron. Sin reescritura de consulta ni calibración de umbrales.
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
