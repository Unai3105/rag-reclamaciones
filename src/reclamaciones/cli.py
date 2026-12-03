"""CLI: `python -m reclamaciones.cli <ingest|search|dictamen>`."""

import argparse
import sys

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


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="reclamaciones")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="Ingesta del corpus BOE y recuento de nodos").set_defaults(
        fn=cmd_ingest
    )
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
