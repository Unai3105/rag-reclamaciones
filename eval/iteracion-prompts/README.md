# Registro de las pasadas de ajuste de prompts

Solo `hibrida`, split `desarrollo` (26 casos), qwen2.5:7b. Se conservan para respaldar las
cifras citadas en `docs/decisiones.md`. **No son resultados finales** y no sustituyen a
`eval/results/`.

| Fichero | Prompts | Dictamen | Extracción exacta | Abstención correcta | Cita |
|---|---|---|---|---|---|
| `0_prompts_iniciales_*` | los de 87d93af..f03d234 | 0,615 | 0,038 | 0,875 | 0,900 |
| `1_primera_pasada_*` | formatos de extracción + relevancia con criterios | 0,654 | 0,192 | 0,875 | 0,833 |
| `2_segunda_pasada_*` | + cita literal de 8-25 palabras (los vigentes) | 0,731 | 0,192 | 0,625 | 0,722 |

`arbol_sucio: true` en las pasadas 1 y 2 (se ejecutaron con los prompts sin commitear). Las
cifras finales, con árbol limpio, están en `eval/results/`.
