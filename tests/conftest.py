from llama_index.core.schema import TextNode


def make_leaf(node_id: str, text: str, norma: str = "N1", articulo: str = "Artículo 1") -> TextNode:
    boe_id, _, bloque = node_id.partition("#")
    meta = {
        "boe_id": boe_id,
        "norma": norma,
        "articulo": articulo,
        "seccion": "",
        "nivel": "apartado",
        "bloque": bloque.split(".")[0],
        "derogado": False,
        "url_fuente": "https://www.boe.es/x",
        "fecha_descarga": "2026-12-03T00:00:00Z",
        "atribucion": "Fuente de los datos: AEBOE",
    }
    return TextNode(
        id_=node_id,
        text=text,
        metadata=meta,
        excluded_embed_metadata_keys=[
            k for k in meta if k not in {"norma", "articulo", "articulo_titulo", "seccion"}
        ],
        excluded_llm_metadata_keys=list(meta),
    )
