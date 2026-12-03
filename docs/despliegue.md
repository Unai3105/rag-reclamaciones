# Despliegue (nota; no está desplegado)

Este repo **no está desplegado en ningún sitio**. Es el camino previsto, sin probar en la nube.

- **Contenedor:** `Dockerfile` en la raíz. Sin Ollama dentro; `RECL_OLLAMA_URL` apunta al servidor
  del modelo. Por defecto sin torch ni modelos HF (la API degrada a BM25 y `/salud` lo indica);
  `--build-arg MODELOS=1` añade el extra `[modelos]`.
- **Dónde correría el LLM:** Ollama necesita GPU para ir con soltura; una instancia con GPU
  (AWS EC2 serie g, Azure serie NC) con Ollama como servicio aparte y la API en un contenedor
  sin GPU (AWS ECS/Fargate, Azure Container Apps) apuntando a él por red privada.
- **Trazas:** `RECL_TRACE_PATH` (JSONL). En la nube se montaría un volumen o se enviaría stdout a
  CloudWatch / Azure Monitor; aquí no se ha configurado.
- **Secretos:** la API no usa claves. Nada que guardar en un gestor de secretos hoy.
- **Pendiente real:** autenticación, límites de tasa, cola para peticiones largas (un dictamen
  tarda segundos con GPU local), y medir latencia en esa infraestructura.
