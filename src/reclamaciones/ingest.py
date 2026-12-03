"""Ingesta con LlamaIndex: lector BOE -> nodos jerárquicos norma -> artículo -> apartado.

- `BOEReader` (BaseReader): un Document por artículo/disposición, con la sección vigente
  (título/capítulo) y la procedencia de la norma en los metadatos.
- `LegalNodeParser` (NodeParser): cada Document -> nodo artículo + nodos apartado.
- `ingest()`: IngestionPipeline con caché, nodos norma, dedupe de hojas idénticas.
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from llama_index.core import Document
from llama_index.core.ingestion import IngestionCache, IngestionPipeline
from llama_index.core.node_parser import NodeParser
from llama_index.core.readers.base import BaseReader
from llama_index.core.schema import BaseNode, NodeRelationship, RelatedNodeInfo, TextNode

APARTADO_RE = re.compile(r"^\d+\.\s")
HEAD_RE = re.compile(r"^((?:Artículo|Disposición|Anexo|ANEXO)[^.]*)\.\s*(.*)$")
MIN_DEDUPE_CHARS = 30

PROVENANCE_KEYS = (
    "boe_id",
    "norma",
    "titulo_norma",
    "url_fuente",
    "fecha_descarga",
    "atribucion",
    "aviso",
)
# Solo estos metadatos entran en el texto que se embebe / se enseña al LLM.
CONTEXT_KEYS = {"norma", "articulo", "articulo_titulo", "seccion"}


def _is_derogado(paragraphs: list[dict]) -> bool:
    body = [p["text"].strip() for p in paragraphs[1:]]
    head = paragraphs[0]["text"].strip()
    return head.endswith("(Derogado)") or (len(body) <= 1 and body == ["(Derogado)"])


class BOEReader(BaseReader):
    """Lee los JSON de data/boe y devuelve un Document por precepto."""

    def load_data(self, boe_dir: str | Path, **kwargs: Any) -> list[Document]:
        docs: list[Document] = []
        for path in sorted(Path(boe_dir).glob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8"))
            meta, seccion = raw["meta"], ""
            for b in raw["blocks"]:
                if b["tipo"] == "encabezado":
                    seccion = ". ".join(p["text"] for p in b["paragraphs"])
                    continue
                if b["tipo"] != "precepto" or not b["paragraphs"]:
                    continue  # el preámbulo no se indexa: no es articulado citable
                head = b["paragraphs"][0]["text"]
                m = HEAD_RE.match(head)
                articulo = m.group(1) if m else head.split(".")[0]
                docs.append(
                    Document(
                        doc_id=f"{meta['boe_id']}#{b['id']}",
                        text="\n".join(p["text"] for p in b["paragraphs"]),
                        metadata={
                            "boe_id": meta["boe_id"],
                            "norma": meta["norma"],
                            "titulo_norma": meta["titulo"],
                            "url_fuente": meta["url_fuente"],
                            "fecha_descarga": meta["fecha_descarga"],
                            "atribucion": meta["atribucion"],
                            "aviso": meta["aviso"],
                            "bloque": b["id"],
                            "articulo": articulo,
                            "articulo_titulo": m.group(2) if m else "",
                            "encabezado": head,
                            "seccion": seccion,
                            "titulo_seccion": seccion,
                            "vigencia": b["vigencia"],
                            "derogado": _is_derogado(b["paragraphs"]),
                            "_paragraphs": [p["text"] for p in b["paragraphs"]],
                        },
                    )
                )
        return docs


def _meta(doc_meta: dict, nivel: str, **extra: Any) -> dict:
    meta = {k: doc_meta[k] for k in PROVENANCE_KEYS}
    meta.update(
        {
            "nivel": nivel,
            "bloque": doc_meta["bloque"],
            "articulo": doc_meta["articulo"],
            "articulo_titulo": doc_meta["articulo_titulo"],
            "seccion": doc_meta["seccion"],
            "vigencia": doc_meta["vigencia"],
            "derogado": doc_meta["derogado"],
        }
    )
    meta.update(extra)
    return meta


def _text_node(node_id: str, text: str, meta: dict) -> TextNode:
    return TextNode(
        id_=node_id,
        text=text,
        metadata=meta,
        excluded_embed_metadata_keys=[k for k in meta if k not in CONTEXT_KEYS],
        excluded_llm_metadata_keys=[k for k in meta if k not in CONTEXT_KEYS],
    )


class LegalNodeParser(NodeParser):
    """Documento (artículo) -> nodo artículo + nodos apartado enlazados padre/hijo."""

    def _parse_nodes(self, nodes, show_progress: bool = False, **kwargs: Any) -> list[BaseNode]:
        out: list[BaseNode] = []
        for doc in nodes:
            dm = doc.metadata
            paragraphs: list[str] = dm["_paragraphs"]
            art_id = doc.node_id
            art = _text_node(art_id, doc.text, _meta(dm, "articulo"))
            art.relationships[NodeRelationship.PARENT] = RelatedNodeInfo(node_id=dm["boe_id"])
            out.append(art)
            if dm["derogado"]:
                continue
            groups: list[list[str]] = []
            last_num = 0
            for text in paragraphs[1:]:
                # Un «1.» que reinicia la numeración es una enumeración interna o una cita
                # de otra norma: se queda en el apartado anterior (los ids deben ser únicos).
                is_new = APARTADO_RE.match(text) and int(text.split(".")[0]) > last_num
                if is_new:
                    last_num = int(text.split(".")[0])
                if is_new or not groups:
                    groups.append([text])
                else:
                    groups[-1].append(text)
            if last_num == 0:
                continue
            children = []
            for g in groups:
                num = int(g[0].split(".")[0]) if APARTADO_RE.match(g[0]) else 0
                child = _text_node(
                    f"{art_id}.{num}", "\n".join(g), _meta(dm, "apartado", apartado=num)
                )
                child.relationships[NodeRelationship.PARENT] = RelatedNodeInfo(node_id=art_id)
                children.append(child)
            art.relationships[NodeRelationship.CHILD] = [
                RelatedNodeInfo(node_id=c.node_id) for c in children
            ]
            out.extend(children)
        return out


@dataclass
class IngestResult:
    nodes: list[BaseNode]
    duplicates_removed: int = 0
    cache_hit: bool = False
    counts: dict = field(default_factory=dict)


def leaf_nodes(nodes: list[BaseNode]) -> list[BaseNode]:
    """Unidades recuperables: hojas (apartados, o artículos sin apartados), sin derogados."""
    return [
        n
        for n in nodes
        if n.metadata["nivel"] != "norma"
        and not n.metadata["derogado"]
        and NodeRelationship.CHILD not in n.relationships
    ]


def _dedupe_key(n: BaseNode) -> str:
    text = n.get_content()
    if n.metadata["nivel"] == "articulo":
        text = text.split("\n", 1)[1] if "\n" in text else ""  # sin la cabecera del artículo
    return hashlib.sha1(" ".join(text.split()).lower().encode("utf-8")).hexdigest()


def _dedupe(nodes: list[BaseNode]) -> tuple[list[BaseNode], int]:
    seen: dict[str, BaseNode] = {}
    drop: set[str] = set()
    for n in leaf_nodes(nodes):
        if len(n.get_content()) < MIN_DEDUPE_CHARS:
            continue
        key = _dedupe_key(n)
        if key in seen:
            drop.add(n.node_id)
            seen[key].metadata.setdefault("alias_ids", []).append(n.node_id)
        else:
            seen[key] = n
    kept = [n for n in nodes if n.node_id not in drop]
    for n in kept:
        kids = n.relationships.get(NodeRelationship.CHILD)
        if kids:
            n.relationships[NodeRelationship.CHILD] = [k for k in kids if k.node_id not in drop]
    return kept, len(drop)


def _norm_nodes(docs: list[Document], articles: list[BaseNode]) -> list[BaseNode]:
    norms: dict[str, TextNode] = {}
    for d in docs:
        dm = d.metadata
        if dm["boe_id"] not in norms:
            meta = {k: dm[k] for k in PROVENANCE_KEYS}
            meta.update(
                nivel="norma", bloque="", articulo="", articulo_titulo="", seccion="", vigencia=""
            )
            meta["derogado"] = False
            norms[dm["boe_id"]] = _text_node(dm["boe_id"], dm["titulo_norma"], meta)
    for a in articles:
        if a.metadata["nivel"] == "articulo":
            norm = norms[a.metadata["boe_id"]]
            norm.relationships.setdefault(NodeRelationship.CHILD, []).append(
                RelatedNodeInfo(node_id=a.node_id)
            )
    return list(norms.values())


def criterio_nodes(path: str | Path) -> list[TextNode]:
    """Criterios parafraseados (data/criterios.yaml) como hojas recuperables."""
    nodes = []
    for c in yaml.safe_load(Path(path).read_text(encoding="utf-8"))["criterios"]:
        f = c["fuente"]
        text = (
            f"{c['id']} ({c['tema']}). {' '.join(c['regla'].split())}\n"
            f"Consecuencia orientativa para la reclamación: {c['resultado_si_se_cumple']}."
        )
        meta = {
            "boe_id": "CRITERIOS",
            "norma": "Criterios de buenas prácticas (parafraseados)",
            "titulo_norma": f"{f['titulo']} ({f['edicion']})",
            "url_fuente": f["url"],
            "fecha_descarga": f["fecha_consulta"],
            "atribucion": f"Parafraseado de: {f['titulo']} (fuente: {f['url']})",
            "aviso": "Criterio parafraseado, no es texto oficial ni asesoramiento legal",
            "nivel": "criterio",
            "bloque": c["id"],
            "articulo": c["id"],
            "articulo_titulo": c["tema"],
            "seccion": "",
            "vigencia": "",
            "derogado": False,
            "tema": c["tema"],
            "resultado_orientativo": c["resultado_si_se_cumple"],
            "articulos_relacionados": [f"{a['boe_id']}#{a['bloque']}" for a in c["articulos_boe"]],
        }
        nodes.append(_text_node(c["id"], text, meta))
    return nodes


def ingest(
    boe_dir: str | Path,
    criterios_path: str | Path | None = None,
    cache_dir: str | Path | None = None,
) -> IngestResult:
    docs = BOEReader().load_data(boe_dir)
    cache_path = Path(cache_dir) / "ingestion_cache.json" if cache_dir else None
    cache = (
        IngestionCache.from_persist_path(str(cache_path))
        if cache_path and cache_path.exists()
        else IngestionCache()
    )
    hit = bool(cache.cache.get_all(collection=cache.collection))
    pipeline = IngestionPipeline(transformations=[LegalNodeParser()], cache=cache)
    parsed = pipeline.run(documents=docs)
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache.persist(str(cache_path))
    nodes = _norm_nodes(docs, parsed) + list(parsed)
    if criterios_path:
        nodes += criterio_nodes(criterios_path)
    nodes, removed = _dedupe(nodes)
    for n in nodes:  # los metadatos internos no viajan en los nodos
        n.metadata.pop("_paragraphs", None)
    counts: dict[str, int] = {}
    for n in nodes:
        counts[n.metadata["nivel"]] = counts.get(n.metadata["nivel"], 0) + 1
    return IngestResult(nodes, removed, hit, counts)
