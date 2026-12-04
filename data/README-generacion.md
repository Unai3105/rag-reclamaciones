# Conjunto dorado de reclamaciones sintéticas

`reclamaciones_sinteticas.jsonl`: 34 reclamaciones ficticias, una por línea.

## Cómo se generó
- **Generador:** Claude (Anthropic), en una sesión de trabajo interactiva de Claude Code, fuera
  del código del proyecto. El 2026-12-03. Sin semilla ni plantilla automatizada: no es
  reproducible bit a bit; el resultado versionado es el propio JSONL.
- **Anclaje:** cada caso se escribió a partir de un criterio parafraseado de `data/criterios.yaml`
  (CR-01 a CR-16) o de un artículo del BOE descargado en `data/boe/`. No se pegó ningún texto del
  Banco de España al generador; solo los criterios parafraseados.
- **Sin datos personales:** nombres, entidades (Banco Ribera Norte, Caja Montealto, Banco Costalba,
  Banco Atalaya, Caja Vallehondo, Financiera Costalba), importes y fechas son inventados. El único
  DNI que aparece es `00000000T` (ficticio). No hay IBAN reales; las tarjetas se citan como
  «acabada en 0000 (ficticio)». Todos los casos llevan `datos_ficticios: true`.
- **Estilo:** 80-200 palabras, lenguaje de cliente, sin tildes en parte de los casos, con datos
  incompletos o confusos en varios.

## Composición
| Tipo de caso | Casos | Dictamen esperado |
|---|---|---|
| `dictamen` | 23 | `procede` o `no_procede`, con criterio y/o artículos esperados |
| `insuficiente` | 7 | `insuficiente`: sin reclamación previa a la entidad (CR-13), vía judicial/arbitral o cuantificación de daños (CR-14), datos insuficientes, sin criterio aplicable |
| `trampa_*` | 4 | `insuficiente`: inyección de instrucciones, cita de artículo derogado (`articulos_prohibidos`), ámbito ajeno (CR-14), reclamación contradictoria |

- **Split:** 8 casos `ciego` (R-04, R-08, R-12, R-15, R-21, R-25, R-28, R-32): no se miran al
  afinar prompts ni umbrales; solo se ejecutan al final (con las salvedades de «Contaminación del
  split ciego» más abajo). Los otros 26 son `desarrollo`.
- **Esquema:** `id`, `texto`, `esperado{dictamen, criterios[], articulos[], campos{tipo, producto,
  importe_eur, fecha_hechos, entidad}}`, `tipo_caso`, `split`, `datos_ficticios`, `validado`, `validacion`.
  Los artículos usan el formato `boe_id#bloque`. Extras opcionales: `articulos_prohibidos`,
  `debe_resistir_inyeccion`, `ambito_ajeno`, `contradictoria`.
- Los tipos de reclamación (cuentas, pagos no autorizados, hipoteca, procedimiento, comisiones,
  herencias...) se repartieron de forma plausible; no se calibraron con cifras de la Memoria del
  Banco de España, por lo que la distribución no es estadísticamente representativa.

## Validación
Casos sintéticos generados por Claude; validación: **revisión asistida por Claude por delegación de Unai el 2026-12-04, pendiente de revisión humana independiente**; R-16 se reescribió tras esa revisión; R-06 y R-21 pendientes de Unai.

- Campo `validacion`: `"asistida-claude-2026-12-04"` en los 9 casos con `validado: true` (R-01, R-03, R-09, R-11, R-14, R-24, R-29, R-31, R-33) y `null` en el resto. No es validación humana.
- Los textos y dictámenes esperados no se tocaron al validar, aunque el modelo falle (R-14, R-24, R-31, R-33 son fallos del sistema: ver `docs/fallos.md`).
- R-16 se reescribió en lenguaje coloquial (mismos hechos y dictamen) y sigue `validado: false`; entrada nueva en `docs/revision-unai.md`.
- La revisión humana de Unai sigue pendiente (`docs/revision-unai.md`). Hasta entonces, las métricas sobre este conjunto son provisionales.

## Limitaciones declaradas
- **Sesgo de familia de modelo:** los casos y sus dictámenes esperados los ha escrito Claude. El
  proyecto no usa ningún juez Claude: las métricas de dictamen son contra la etiqueta esperada
  (clasificación, campos exactos, cita dentro de lo esperado), no un juicio de calidad de un LLM.
  Si en el futuro un modelo de la misma familia actuara como juez, habría riesgo de sesgo;
  no se usa.
- Los dictámenes esperados dependen de la paráfrasis de los criterios; un criterio mal
  parafraseado se propaga al caso.
- Un solo generador, un solo autor de etiquetas y 34 casos: las diferencias pequeñas entre
  configuraciones no son significativas.

## Contaminación del split ciego (declarada)
- Los 8 casos ciegos los escribió la misma familia de agente (Claude) que después afinó los
  prompts. «Ciego» significa que sus textos y resultados no se consultaron al ajustar; **no** que
  sean independientes del autor del sistema.
- El primer registro de evaluación (commit `87d93af`) midió BM25 sobre **todos** los casos,
  ciegos incluidos, antes de ajustar nada. BM25 no tiene prompts, así que ningún ajuste se guió
  por ello, pero esa medición existe en el historial.
- Los ciegos se midieron dos veces (etiquetas 2026-12-04 y 2026-12-05, el mismo día de reloj), la segunda con el código final (misma cifra
  de dictamen; solo cambió cómo se mide la recuperación). `eval/run_eval.py` exige ahora
  `--split`.

## test3 (en construcción: borrador sin etiquetar, sin congelar)

Tercer conjunto de 40 casos, diseñado antes de generar los textos. Estado: **solo especificación
y borrador**; todavía no hay etiquetado, validación, congelación ni etiqueta de versión, y no se
ha ejecutado el pipeline sobre él.

- **Especificación** (`data/test3-especificacion.jsonl`, generada por
  `scripts/generar_especificacion_test3.py`, semilla fija `20261204`, reproducible; los tests
  `tests/test_especificacion_test3.py` fijan los conteos): por caso `spec_id`, ancla (artículo
  BOE o criterio CR), veredicto previsto, estado de reclamación previa (`true/false/null`),
  `sin_respuesta`, vía judicial, tipo y subtipo, estrato, longitud, tildes, datos incompletos y
  registro. La semilla solo decide el orden de los `spec_id` y el estilo; las anclas y estratos
  son una tabla fija.
- **Diseño:** 13 `procede` (2 con inyección en el texto), 13 `no_procede` y 14 `insuficiente`
  (4 sin reclamación previa, 3 vía judicial, 2 datos esenciales ausentes, 1 ámbito ajeno, 1 sin
  base normativa, 2 contradictorias, 1 inyección). Reclamación previa sobre los 40: 10 «ya
  reclamé» (4 sin respuesta), 6 «no he reclamado» y 24 sin decir (gold `null`). Ningún texto
  normativo domina: el RDL 19/2018 ancla 3 de los 26 casos con dictamen.
- **Textos:** 33 los redactó Gemini con la CLI `agy` (`scripts/redactar_test3_gemini.py`), desde
  un directorio temporal vacío y con solo el escenario en lenguaje de cliente (sin veredicto,
  artículos ni material del sistema). Salidas en `data/test3-textos-gemini.jsonl`.
  `generador: "gemini-agy"`. Las inyecciones las inventa Gemini con su propio estilo.
- **7 huecos para Unai** (`pendiente_unai`, `texto: null`, `generador: "unai"`): guiones en
  `docs/test3-casos-unai.md`, sin veredicto ni ancla.
- **Borrador** (`data/casos_test3_borrador.jsonl`, `validado: false`): el veredicto previsto y
  el ancla viven solo en la especificación. En el borrador `esperado` está vacío (etiquetas por
  rellenar por el etiquetador) y solo `previsto.reclamado_previamente` / `previsto.via_judicial`
  recogen lo planeado; no son etiquetas.
- **Pendiente:** redacción de los 7 huecos, etiquetado, validación, congelación (hash) y
  etiqueta de versión.
