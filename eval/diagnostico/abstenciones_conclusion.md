
## T4. Conclusión

1. HECHO (medición oficial, n=13 indebidas; test 11, desarrollo 2): en 11/13 el artículo correcto estaba en el top-5 (v1 = v2); solo 1/13 es fallo de búsqueda con búsqueda ejecutada (T-04) y 1/13 no tuvo búsqueda (inyección, T-25).
2. HECHO: por etapa, las 13 indebidas son 5 `insuficiente` del modelo, 4 `evaluar` con 0 relevantes, 2 citas no verificables, 1 regla de admisibilidad (T-28: extractor puso `reclamado_previamente_a_la_entidad=False`) y 1 detector de inyección; es decir, la abstención indebida se concentra en evaluar/dictamen/extracción, no en recuperar.
3. HIPÓTESIS (no medida): hit@5 True solo dice que algún artículo gold está entre 5 candidatos, no que estén todos los necesarios ni que el fragmento sea legible para el modelo de 7B; no se ha probado qué parte es fallo del modelo y qué parte etiqueta sintética discutible.
4. La remedición con el código actual mueve un caso por conjunto (indebidas 13 -> 13 en total; test 11 -> 10, desarrollo 2 -> 3) con la misma conclusión (12/13 hit@5 True); n pequeño y sin validar por humanos, no concluyente en tasas.
