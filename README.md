# Gestor de reclamaciones fundamentado (RAG con citas y abstención)

Estado: fases 0-4 del `docs/plan.md` (base, corpus, ingesta, recuperación, grafo). API,
evaluación del dictamen y documentación completa llegan en las fases 5-8.

RAG sobre normativa bancaria española (BOE) y criterios parafraseados del Banco de España:
clasifica una reclamación, extrae campos, recupera fragmentos (BM25 + vectorial + RRF,
reranker opcional) y emite un dictamen `procede | no_procede | insuficiente` con citas
literales verificadas, o se abstiene. Datos de reclamaciones 100 % ficticios.

## Comandos (Windows: `.\scripts\tareas.ps1 <tarea>`; resto: `make <tarea>`)
| Tarea | Qué hace |
|---|---|
| `setup` | venv + dependencias fijadas (`requirements.lock`) |
| `test` / `lint` | pytest / ruff |
| `corpus` | descarga las 7 normas del BOE a `data/boe/` |
| `ingest` | ingesta y recuento de nodos |
| `retrieval` | `eval/retrieval.py`: hit@k, MRR, recall@k por configuración |
| `search` | `search "consulta"` (BM25 si no hay embeddings) |
| `dictamen` | `dictamen "texto de la reclamación"` |

Config por variables `RECL_*` (ver `.env.example`; sin secretos). Modelos reales (Ollama
`qwen2.5:7b-instruct`, `BAAI/bge-m3`, `BAAI/bge-reranker-v2-m3`): `scripts/setup-modelos.ps1`.
Sin ellos el sistema degrada: recuperación BM25 y dictamen `insuficiente` con
`abstain=true`, motivo «LLM no disponible» y las evidencias recuperadas.

## Procedencia
Normas: BOE, legislación consolidada (API de datos abiertos). Fuente de los datos: Agencia
Estatal Boletín Oficial del Estado. Textos informativos, no oficiales; reutilización conforme a
https://www.boe.es/informacion/aviso_legal/. Criterios: parafraseados de la Memoria de
Reclamaciones 2025 del Banco de España (© Banco de España), citada en `data/criterios.yaml`.
No es asesoramiento legal.
