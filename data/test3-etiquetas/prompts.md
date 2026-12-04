# Prompts de etiquetado test3

Nota: el texto literal enviado no se guardó en un archivo; lo de abajo es el encargo tal y como
lo describió quien lanzó los etiquetadores (resumen fiel, no copia byte a byte).

## Etiquetador A (subagente Claude)
Actúa como etiquetador jurídico independiente. Trabaja solo con la carpeta `etiquetado_test3`
(definiciones.md, casos_ciegos.jsonl, criterios.yaml, boe/). Devuelve un JSONL con los campos
`id`, `dictamen`, `reclamado_previamente`, `via_judicial`, `referencias`, `confianza`, `motivo`.

## Etiquetador B (Gemini vía agy)
`agy -p`, una sola llamada con los 40 casos, leyendo desde la carpeta ciega `definiciones.md`,
`casos_ciegos.jsonl`, `criterios.yaml` y `boe/`. Misma salida JSONL que A.
