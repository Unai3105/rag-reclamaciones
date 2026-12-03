"""Lectura del texto consolidado del BOE (API de datos abiertos, XML por bloques)."""

import xml.etree.ElementTree as ET

SKIP_TIPOS = {"firma", "nota_inicial"}


def parse_texto_xml(xml: str | bytes) -> list[dict]:
    """Devuelve los bloques con su versión vigente (la última de cada bloque)."""
    root = ET.fromstring(xml if isinstance(xml, bytes) else xml.encode("utf-8"))
    texto = root.find("data/texto")
    if texto is None:
        raise ValueError("Respuesta del BOE sin <texto>")
    blocks: list[dict] = []
    for b in texto.findall("bloque"):
        tipo = b.get("tipo", "")
        versions = b.findall("version")
        if tipo in SKIP_TIPOS or not versions:
            continue
        v = versions[-1]
        paragraphs = []
        for p in v.findall("p"):
            text = " ".join("".join(p.itertext()).split())
            if text:
                paragraphs.append({"cls": p.get("class") or "", "text": text})
        blocks.append(
            {
                "id": b.get("id", ""),
                "tipo": tipo,
                "titulo": b.get("titulo", ""),
                "vigencia": v.get("fecha_vigencia", ""),
                "paragraphs": paragraphs,
            }
        )
    return blocks
