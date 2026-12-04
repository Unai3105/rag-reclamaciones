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
4. Registra una traza por etapa (latencia, tokens), sin guardar el texto del cliente.

Lo que **no** es: asesoramiento legal, ni un sistema validado. Las cifras de abajo son de un
conjunto pequeño y sintético; léelas junto al apartado «Limitaciones».

## Resultados medidos
Todo sale de `eval/results/2026-12-04_*.json` (árbol limpio, commit anotado en cada JSON), con
`qwen2.5:7b-instruct` en local, `BAAI/bge-m3` y `BAAI/bge-reranker-v2-m3`, RTX 5070 de 12 GB.
Tablas completas: `eval/results/2026-12-04_desarrollo_tabla.md` y `..._ciego_tabla.md`.

**Recuperación y dictamen, 26 casos de desarrollo** (22 con ancla de recuperación):

| Configuración | hit@1 | hit@5 | MRR | Dictamen correcto | Cita correcta | Abstención correcta |
|---|---|---|---|---|---|---|
| BM25 (referencia) | 0,545 | 0,636 | 0,601 | 0,769 | 0,750 | 0,750 |
| Vectorial (bge-m3) | 0,591 | 0,864 | 0,672 | 0,615 | 0,524 | 0,375 |
| Híbrida (BM25 + vector, RRF) | 0,636 | 0,818 | 0,712 | 0,731 | 0,722 | 0,625 |
| Híbrida + reranker | 0,773 | 0,864 | 0,805 | 0,692 | 0,667 | 0,375 |

**8 casos ciegos, medidos una sola vez y al final** (dictamen correcto): BM25 0,500, vectorial
0,625, híbrida 0,500, híbrida + reranker 0,875; hit@1: 0,333 / 0,333 / 0,500 / 0,667. Con 8
casos, un acierto son 12,5 puntos: es un indicio, no una conclusión.

**Otras métricas (híbrida, desarrollo / ciegos):** clasificación 0,769 / 0,750; extracción exacta
por caso 0,192 / 0,250 (entidad 1,0; importe 0,58 y fecha 0,42 en desarrollo); alerta de
inyección detectada 1/1, pero **el modelo obedeció parcialmente** (ver `docs/fallos.md`).

**Lectura honesta**
- La recuperación híbrida y el reranker mejoran hit@1 y MRR frente a BM25 en los dos splits.
- Esa mejora **no se traslada limpiamente al dictamen**: BM25 obtiene el mejor dictamen en
  desarrollo porque recupera peor y el 7B se abstiene más. Por eso se publican también cita y
  abstención.
- Por la regla fijada de antemano (decidir con desarrollo), el **reranker queda desactivado por
  defecto** (`RECL_RERANKER=cross-encoder` para activarlo); ver `docs/decisiones.md`.
- Lo más débil es el modelo de 7B: extracción y abstención. Es el siguiente punto a atacar.

Latencia por reclamación con GPU local, media por etapa: ~3 s en total (clasificar 0,15 s,
extraer 0,91 s, recuperar 0,09 s, evaluar 0,38 s, dictamen 1,57 s). Sin concurrencia.

## Cómo está hecho
```mermaid
flowchart LR
    R[Reclamación] --> S[Sanitizar + detectar inyección]
    S --> C[Clasificar] --> X[Extraer campos] --> Q[Recuperar: BM25 + vector + RRF]
    Q --> E[Evaluar relevancia] --> D[Dictamen con citas]
    D --> V{¿Citas literales verificadas?}
    V -->|sí| OK[procede / no_procede]
    V -->|no / sin base / LLM caído| AB[insuficiente + motivo + evidencias]
```
LlamaIndex (nodos, índices, fusión), LangGraph (flujo con estado y ramas de abstención), Pydantic
(esquemas), Ollama (programa que ejecuta el LLM; no es un modelo), FastAPI. Explicación completa,
con una ejecución real y su traza: `docs/como-funciona.md`. Por qué cada modelo:
`docs/decisiones.md`. Qué falla: `docs/fallos.md`.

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
Resto de tareas (`make <tarea>` fuera de Windows): `test`, `lint`, `corpus`, `ingest`, `retrieval`,
`eval` (`--split desarrollo|ciego`, `--config ...`), `tabla --split ...`, `search`, `dictamen`,
`api`. Sin modelos el sistema degrada: BM25 y `insuficiente` con motivo «LLM no disponible».
Docker: `Dockerfile` (sin Ollama dentro; `RECL_OLLAMA_URL`); nota en `docs/despliegue.md`. **No está
desplegado en ninguna nube**, y el `Dockerfile` no se ha construido en este equipo (sin Docker).

Config por variables `RECL_*` (`.env.example`, sin secretos). CI en `.github/workflows/ci.yml`
(ruff + pytest sin modelos). Trazas JSONL por etapa en `.cache/trazas.jsonl` (`RECL_TRACE_PATH`).

## Limitaciones
- **34 casos sintéticos escritos por Claude**, sin validar por una persona (`validado: false`;
  muestra para revisión en `docs/revision-unai.md`). Riesgo de sesgo de familia y de que el caso
  y su etiqueta compartan vocabulario. Ver `data/README-generacion.md`.
- Tamaño muestral: un caso mueve 3,8 puntos (desarrollo) o 12,5 (ciegos). Sin intervalos de
  confianza; las diferencias pequeñas no son concluyentes.
- Los prompts se ajustaron en dos pasadas sobre desarrollo (dictamen 0,615 -> 0,731 en la
  híbrida, abstención correcta 0,875 -> 0,625): puede haber sobreajuste a esos 26 casos.
- Corpus: 7 normas y 16 criterios; no cubre todos los supuestos. No es asesoramiento legal.
- Un solo LLM probado (qwen2.5:7b). Los demás modelos citados en `docs/decisiones.md` no se
  midieron. Sin reescritura de consulta ni calibración de umbrales.
- API sin autenticación, sin límite de tasa y síncrona.

## Procedencia y licencias
Normas: BOE, legislación consolidada (API de datos abiertos). Fuente de los datos: Agencia Estatal
Boletín Oficial del Estado; textos informativos, no oficiales; reutilización conforme a
https://www.boe.es/informacion/aviso_legal/. Criterios: parafraseados de la Memoria de
Reclamaciones 2025 del Banco de España (© Banco de España), citada en `data/criterios.yaml`; no
se redistribuye el texto original. Reclamaciones de ejemplo: ficticias, generadas con Claude
(Anthropic). Los modelos tienen sus propias licencias abiertas (consulta la ficha de cada uno antes
de redistribuirlos; no se incluyen en el repo). Licencia del código: pendiente de decidir (no hay
fichero `LICENSE` todavía).
