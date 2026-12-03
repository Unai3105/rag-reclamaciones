# Plan — Gestor de reclamaciones fundamentado (RAG con citas y abstención)

Problema (voz del cliente): «Cada reclamación nos cuesta 40 min: clasificarla, extraer datos, localizar qué norma/criterio aplica y redactar un dictamen auditable.»
Oferta (LinkedIn 4484460580, leída 2026-12-03): Python ≥4 años, prompt chains/workflows, **APIs y microservicios**, LangChain + LlamaIndex + RAG, tests automáticos, AWS/Azure, NumPy/Pandas. → el repo incluye API FastAPI, Dockerfile, CI y notas de despliegue (sin afirmar despliegue real).

Restricciones: coste 0; LLM local Ollama; Claude solo fuera del repo (datos sintéticos/juez, declarado); datos 100 % ficticios; sin secretos; sin push.

| Fase | Entrega | Criterio de aceptación (verificable) |
|---|---|---|
| 0 Base | repo, pyproject con deps fijadas, config por env, Makefile, CI | `make test` verde en limpio |
| 1 Corpus | normas BOE descargadas por script (fecha, fuente, licencia en metadatos) + 12-16 criterios parafraseados (`data/criterios.yaml`) | script reproducible; cada criterio tiene id, fuente, fecha |
| 2 Ingesta | LlamaIndex: nodos jerárquicos norma→artículo→apartado, metadatos, dedupe, caché | tests: nº de nodos, todo nodo con metadatos, idempotencia |
| 3 Recuperación | BM25 + vectores + RRF (LlamaIndex), reranker opcional, filtros | `eval/retrieval.py` imprime hit@k/MRR/recall@k por configuración |
| 4 Grafo | LangGraph: clasificar→extraer→recuperar→evaluar relevancia→dictamen\|abstención; salida Pydantic; defensa de inyección | tests con LLM simulado; test de inyección; modo sin LLM definido (devuelve evidencia + `abstain`, «servicio degradado») |
| 5 Dorado y evaluación | 30-36 casos (≈22 con dictamen, ≈7 sin respuesta, ≈4 trampas; 8 ciegos) + `make eval` | tabla de ablaciones medida (vectorial→híbrida→+rerank→…); métricas de dictamen, extracción y cita; juez/limitaciones declarados |
| 6 API y trazas | FastAPI `/dictamen`, trazas JSONL por etapa (latencia, tokens), reintentos acotados | test de API; traza visible en ejecución real |
| 7 Docs | README (dolor→solución→resultados medidos→diagrama→limitaciones→licencias), `data/README-generacion.md`, LICENSE | toda cifra del README sale de `eval/results/*.json` |
| 8 Revisión | `revisor` sobre la rama; muestra de 10-15 casos para Unai (`docs/revision-unai.md`) | hallazgos críticos resueltos |

Paralelismo: solo Fase 1 (datos) y Fase 0 son independientes; el resto en serie (contexto compartido).
