# Pendiente de decisión de Unai

1. **Revisión humana del split `test`** (`docs/revision-unai-test.md`, 10 casos de muestra):
   ningún caso de `test` está validado. No bloquea nada, pero las cifras de `test` son
   provisionales hasta entonces. Si cambia una etiqueta, el fichero está congelado por hash:
   habría que registrar el cambio y decidir si se vuelve a medir (`test` se midió dos veces: 2026-12-08 sin las correcciones y 2026-12-10 con ellas; `test2` una).
2. **Revisión humana de los 9 casos de desarrollo con validación asistida** y de R-06 y R-21
   (`docs/revision-unai.md`), como antes.
3. **Política de inyección:** el sistema se abstiene ante cualquier patrón sospechoso
   (`posible_inyeccion`), incluso si la reclamación fuera legítima. Confirmar que es lo
   deseado o pedir una política menos estricta (p. ej. avisar sin abstenerse).
4. **Reranker por defecto:** sigue activado (mejora hit@5 y MRR en desarrollo). En `test` la
   abstención correcta cae a 0,31 con él (0,69 sin él), pero la abstención indebida baja de
   0,61 a 0,30: el balance depende de qué error pese más y su efecto sobre la abstención es
   dudoso (n = 13 y 23, intervalos solapados). No se cambió mirando `test`. Decidir: mantenerlo,
   o volver a `none` hasta calibrar (punto «abstención por score-gap» de la hoja de ruta).
5. **Fusión:** la rama `feat/mejoras` está sin subir ni fusionar (sin push, por instrucción).
   Hace falta tu OK para subirla y abrir PR.
6. **Vault:** `ficha.md`, `pendiente.md` e `indice.md` del proyecto no se han actualizado desde
   este agente (solo lectura); lo hace la sesión principal.
7. **Revisión humana independiente de `test`, `test2` y `desarrollo`:** las etiquetas de los
   tres conjuntos son de Claude (`test2` con segundo pase ciego del mismo tipo de agente, κ = 0,90,
   41/44 casos; ver `data/test2-erratas.md`). Nada es «validado» en sentido humano. Las
   correcciones de etiquetas posteriores a la medición solo se anotan en la fe de erratas.
8. **Casos escritos por personas ajenas** (diseño de la pasada 2: ≥ 3 autores, ≥ 60-80 casos,
   etiquetado por otras personas, un etiquetador con formación jurídica): es lo que daría un
   `test3` realmente independiente. Con 41 casos de un LLM solo se detectan mejoras de unos 15
   puntos o más.
9. **Calibración (si quieres seguir):** el umbral del reranker y la abstención por score-gap
   necesitan un conjunto de calibración independiente (≥ 60 casos, disjunto de desarrollo y de
   `test2`) que no existe. Sin él no se implementan.
10. **Custodia de `test2`:** el fichero vive en el repo (con hash). El diseño de la pasada 2
    proponía guardarlo fuera, con un custodio distinto de quien ajusta el sistema. Decide si
    quieres ese nivel de garantía para la siguiente ronda.
