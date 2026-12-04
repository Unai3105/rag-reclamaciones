# Prompts e informes de los especialistas

Tras la caída de `desarrollo` a `test` (dictamen 0,81 -> 0,39) se encargaron análisis a agentes
de Claude en dos pasadas independientes. Aquí están los tres prompts usados y los informes de
las dos pasadas, para que cualquiera pueda ver qué se pidió y qué se contestó. La comparación
está en `docs/contraste-pasadas.md`.

## Método y qué pasada usó cuál

| Fichero | Qué es | Pasada | Cómo se obtuvo |
|---|---|---|---|
| `prompt-1-diagnostico.md` | Prompt de diagnóstico de la brecha | Solo pasada 2 | Redactado en un paso previo de ingeniería de prompts |
| `prompt-2-investigacion.md` | Prompt de investigación | Solo pasada 2 | Ídem |
| `prompt-3-diseno-mejoras.md` | Prompt de diseño de `test2` y correcciones | Solo pasada 2 | Ídem |
| `../diagnostico-brecha.md` (+ `../../eval/diagnostico/`) | Informe de diagnóstico | Pasada 1 | Briefing directo, sin paso previo de prompt |
| `pasada1-investigacion.md` | Informe de investigación | Pasada 1 | Briefing directo, sin paso previo de prompt |
| `pasada2-diagnostico.md` | Informe de diagnóstico | Pasada 2 | Con `prompt-1` |
| `pasada2-investigacion.md` | Informe de investigación | Pasada 2 | Con `prompt-2` |
| `pasada2-diseno-mejoras.md` | Informe de diseño | Pasada 2 | Con `prompt-3` |

- **Pasada 1:** el encargo se dio directamente al agente (briefing en la propia conversación,
  que no se guardó como fichero). Su diagnóstico es `docs/diagnostico-brecha.md`; su investigación,
  `pasada1-investigacion.md`. No hubo un informe de diseño aparte: el diseño de esa pasada son las
  «correcciones generales» del diagnóstico y las «mejoras recomendadas» de la investigación.
- **Pasada 2:** método de tres pasos (según el encargo de esta tarea): un paso previo de
  ingeniería de prompts produjo un prompt por tarea (diagnóstico, investigación, diseño), cada
  uno con rol, objetivo, contexto y formato de entrega, y esos prompts se ejecutaron en agentes
  nuevos. El detalle exacto de cada paso no está registrado en los ficheros.
- Lo que aquí se afirma sobre quién escribió cada prompt sale del encargo de esta tarea; los
  propios ficheros no lo registran.

## Honestidad

- Todos los informes son de agentes de Claude, sin revisión humana independiente. Las
  clasificaciones manuales de fallos y los rangos de la brecha son juicio del agente.
- Las citas y enlaces de las investigaciones son mayoritariamente preprints y fichas de
  modelos; ambos informes marcan lo `[no verificado]` o `[no leído]`. No se usa ninguna cifra
  externa como objetivo.
- Los dos informes de diagnóstico leyeron los casos de `test`: por eso `test` ya no es
  independiente y no se usa para decidir. `test2` se escribió después y solo se usa para medir.
- Las rutas de los prompts (por ejemplo, la ruta absoluta del repo) son las del equipo donde se
  ejecutaron; no son una configuración del proyecto.
- Los informes se copian sin editar. Donde mencionan ficheros que no existen (por ejemplo,
  `eval/consulta.py`, que es `src/reclamaciones/consulta.py`), el error es del informe.

- Las rutas personales de los prompts se sustituyeron por marcadores `<RAIZ_DEL_REPO>` y `<DIR_DE_TRABAJO>`.
