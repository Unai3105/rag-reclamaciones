# Etiquetado ciego del test3

## Método
- 40 casos (`data/casos_test3_borrador.jsonl`, textos de Gemini y de Unai). Cada etiquetador recibió una carpeta ciega con ids anónimos (C01..C40): `definiciones.md`, `casos_ciegos.jsonl` (solo texto), `criterios.yaml` y `boe/`. No vio la especificación, el veredicto previsto, el estrato ni el subtipo. Mapa id anónimo -> spec_id: `data/test3-etiquetas/mapa.json`.
- Salida por caso: dictamen, reclamado_previamente, via_judicial, referencias, confianza, motivo.
- Etiquetadores: **A** subagente Claude; **B** Gemini vía `agy -p` (una llamada con los 40 casos). Prompts (resumen, no literal): `data/test3-etiquetas/prompts.md`.
- Acuerdo: `python eval/diagnostico/kappa_test3.py` (κ de Cohen, acuerdo bruto, matriz, κ contra la especificación). Discrepancias y arbitraje: `docs/test3-arbitraje.md`.

## Límites
- A declaró que NO leyó en detalle el texto de los artículos de `boe/`: sus referencias salen de los criterios y de conocimiento jurídico. Las referencias de A son menos fiables que las de B.
- A y B son modelos de lenguaje, no humanos; no son independientes de quien redactó casos y especificación (también modelos). Un acuerdo A=B no prueba que la etiqueta sea correcta.
- n=40: κ imprecisa (IC95 aproximado de ±0,15-0,20); clases pequeñas (6-18 casos).
- κ contra la especificación solo es válida porque se calcula después de etiquetar a ciegas.
- La etiqueta definitiva requiere el arbitraje de Unai en los casos en desacuerdo.

## Fechas
Los casos se ambientan en diciembre de 2026 (fecha ficticia de los textos). Eso no es el reloj real: hoy es 2026-12-04 y el etiquetado se hizo en esta fecha.

## Estado
Sin arbitrar, sin congelar: no se ha generado `casos_test3.jsonl` ni hash.
