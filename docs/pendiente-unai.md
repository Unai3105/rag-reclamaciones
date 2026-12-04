# Pendiente de decisión de Unai

1. **Revisión humana del split `test`** (`docs/revision-unai-test.md`, 10 casos de muestra):
   ningún caso de `test` está validado. No bloquea nada, pero las cifras de `test` son
   provisionales hasta entonces. Si cambia una etiqueta, el fichero está congelado por hash:
   habría que registrar el cambio y decidir si se vuelve a medir (hoy se midió una sola vez).
2. **Revisión humana de los 9 casos de desarrollo con validación asistida** y de R-06 y R-21
   (`docs/revision-unai.md`), como antes.
3. **Política de inyección:** el sistema se abstiene ante cualquier patrón sospechoso
   (`posible_inyeccion`), incluso si la reclamación fuera legítima. Confirmar que es lo
   deseado o pedir una política menos estricta (p. ej. avisar sin abstenerse).
4. **Reranker por defecto:** está activado (mejora hit@5 y MRR en desarrollo) pero en `test`
   la abstención correcta cae a 0,31 con él. Decidir si se mantiene o se vuelve a `none` hasta
   calibrar el umbral (primer punto de «Siguiente iteración» del README).
5. **Fusión:** la rama `feat/mejoras` está sin subir ni fusionar (sin push, por instrucción).
   Hace falta tu OK para subirla y abrir PR.
6. **Vault:** `ficha.md`, `pendiente.md` e `indice.md` del proyecto no se han actualizado desde
   este agente (solo lectura); lo hace la sesión principal.
