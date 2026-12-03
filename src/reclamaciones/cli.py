"""CLI: `python -m reclamaciones.cli <ingest|search|dictamen>`."""

import argparse
import sys
from pathlib import Path

from reclamaciones.config import get_settings
from reclamaciones.ingest import ingest, leaf_nodes


def cmd_ingest(_: argparse.Namespace) -> int:
    s = get_settings()
    res = ingest(s.data_dir / "boe", s.data_dir / "criterios.yaml", cache_dir=s.cache_dir)
    print(f"Nodos por nivel: {res.counts}")
    print(f"Hojas recuperables: {len(leaf_nodes(res.nodes))}")
    print(f"Duplicados eliminados: {res.duplicates_removed}")
    print(f"Caché de ingesta reutilizada: {'sí' if res.cache_hit else 'no'}")
    return 0


def cmd_search(a: argparse.Namespace) -> int:
    from reclamaciones.service import Servicio

    srv = Servicio.desde_settings()
    for al in srv.alertas:
        print(f"[aviso] {al}")
    for h in srv.buscar(a.consulta, a.k):
        print(f"{h.score:7.3f}  {h.node_id}  {h.metadata['norma']} {h.metadata['articulo']}")
        print(f"         {' '.join(h.text.split())[:140]}")
    return 0


def cmd_dictamen(a: argparse.Namespace) -> int:
    from reclamaciones.service import Servicio

    texto = Path(a.archivo).read_text(encoding="utf-8") if a.archivo else a.texto
    out = Servicio.desde_settings().dictaminar(texto)
    print(out.model_dump_json(indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="reclamaciones")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="Ingesta del corpus BOE y recuento de nodos").set_defaults(
        fn=cmd_ingest
    )
    p = sub.add_parser("search", help="Recuperación sobre el corpus (BM25 si no hay embeddings)")
    p.add_argument("consulta")
    p.add_argument("-k", type=int, default=5)
    p.set_defaults(fn=cmd_search)
    p = sub.add_parser("dictamen", help="Dictamen de una reclamación (texto o --archivo)")
    p.add_argument("texto", nargs="?", default="")
    p.add_argument("--archivo")
    p.set_defaults(fn=cmd_dictamen)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
