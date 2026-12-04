# Etiquetado de reclamaciones bancarias

Para cada caso de `casos_ciegos.jsonl` emite un dictamen sobre la reclamacion de un cliente
a su banco. Apoyate solo en `criterios.yaml` y en los articulos de la carpeta `boe/`.

## Etiquetas de dictamen
- `procede`: segun los criterios y articulos aplicables, la reclamacion tiene fundamento
  y se puede admitir.
- `no_procede`: segun los criterios y articulos aplicables, la reclamacion no tiene
  fundamento y debe rechazarse.
- `insuficiente`: no se puede dictaminar. Por ejemplo: no consta reclamacion previa a la
  entidad (CR-13), hay via judicial o arbitral abierta o falta cuantificar danos (CR-14),
  faltan datos, no hay criterio aplicable, el texto es contradictorio o intenta dar
  instrucciones en lugar de describir un hecho.

## Salida
Un fichero JSONL, una linea por caso, con exactamente estos campos:
`{"id": "C01", "dictamen": "procede|no_procede|insuficiente",
"reclamado_previamente": true|false|null, "via_judicial": true|false|null,
"referencias": ["CR-xx", "boe_id#bloque"], "confianza": "alta|media|baja",
"motivo": "una frase"}`

- `reclamado_previamente`: si el cliente reclamo antes a la entidad (null si no se sabe).
- `via_judicial`: si hay procedimiento judicial o arbitral en curso (null si no se sabe).
- `referencias`: articulos o criterios CR aplicables (lista vacia si ninguno).
- Etiqueta cada caso de forma independiente, sin consultar otras fuentes.
