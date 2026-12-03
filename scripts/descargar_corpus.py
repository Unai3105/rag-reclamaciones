"""Descarga reproducible de las normas del BOE (legislación consolidada, datos abiertos).

Uso: python scripts/descargar_corpus.py [--out data/boe]

Guarda un JSON por norma con metadatos de procedencia (fecha de descarga, URL, id BOE,
atribución y aviso). Fuente de los datos: Agencia Estatal Boletín Oficial del Estado.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import httpx

from reclamaciones.boe import parse_texto_xml

API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/{id}"
AVISO_LEGAL = "https://www.boe.es/informacion/aviso_legal/"
ATRIBUCION = "Fuente de los datos: Agencia Estatal Boletín Oficial del Estado"
AVISO = (
    "Texto consolidado informativo, no oficial; solo tienen validez los textos publicados "
    "en el BOE. Reutilización conforme a las condiciones del aviso legal del BOE."
)

# Identificadores verificados contra la API el 2026-12-03 (búsqueda por título).
NORMAS = {
    "BOE-A-2004-5290": "ECO/734/2004",
    "BOE-A-2012-14363": "ECC/2502/2012",
    "BOE-A-2011-17015": "EHA/2899/2011",
    "BOE-A-2007-20555": "RDL 1/2007",
    "BOE-A-1998-8789": "Ley 7/1998",
    "BOE-A-2019-3814": "Ley 5/2019",
    "BOE-A-2018-16036": "RDL 19/2018",
}


def get(client: httpx.Client, url: str, accept: str) -> httpx.Response:
    last: Exception | None = None
    for _ in range(3):
        try:
            r = client.get(url, headers={"Accept": accept})
            r.raise_for_status()
            return r
        except httpx.HTTPError as e:  # reintento acotado
            last = e
    raise RuntimeError(f"No se pudo descargar {url}: {last}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "data/boe")
    out: Path = ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    ahora = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with httpx.Client(timeout=60, follow_redirects=True) as c:
        for boe_id, corto in NORMAS.items():
            base = API.format(id=boe_id)
            m = get(c, base + "/metadatos", "application/json").json()["data"][0]
            blocks = parse_texto_xml(get(c, base + "/texto", "application/xml").content)
            doc = {
                "meta": {
                    "boe_id": boe_id,
                    "norma": corto,
                    "titulo": m["titulo"],
                    "fecha_publicacion": m["fecha_publicacion"],
                    "fecha_actualizacion_boe": m["fecha_actualizacion"],
                    "url_eli": m.get("url_eli", ""),
                    "url_fuente": m["url_html_consolidada"],
                    "url_api": base + "/texto",
                    "fecha_descarga": ahora,
                    "atribucion": ATRIBUCION,
                    "aviso": AVISO,
                    "licencia_url": AVISO_LEGAL,
                },
                "blocks": blocks,
            }
            path = out / f"{boe_id}.json"
            path.write_text(
                json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
            )
            print(f"{boe_id} {corto}: {len(blocks)} bloques -> {path.name}")


if __name__ == "__main__":
    main()
