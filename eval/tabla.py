"""Tabla Markdown de ablaciones a partir de eval/results/*.json.

Uso: python eval/tabla.py [--fecha 2026-12-03] [--out eval/results/TABLA.md]
Sin --fecha usa, por configuración, el resultado más reciente. Lo `no_disponible` se muestra
como tal, sin cifras.
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDEN = ["bm25", "base", "hibrida", "hibrida_rerank"]
REC = ("hit@1", "hit@3", "hit@5", "mrr", "recall_criterio@5", "recall_articulo@5")
DIC = (
    "clasificacion",
    "extraccion_caso_exacto",
    "dictamen",
    "cita_correcta",
    "abstencion_correcta",
)
CAB = [
    "Configuración", "Estado", "n recup.", "n dict.", "hit@1", "hit@3", "hit@5", "MRR",
    "recall crit.@5 (n)", "recall art.@5 (n)",
    "Clasificación", "Extracción", "Dictamen", "Cita (n)", "Abstención (n)",
]  # fmt: skip


def _f(v) -> str:
    return "n/d" if v is None else f"{v:.3f}"


def _fila(r: dict) -> str:
    estado = r["estado"].replace("_", " ")
    rec, dic = r["recuperacion"], r["dictamen"]
    if rec["estado"] == "medido":
        a = [_f(rec["metricas"][k]) for k in REC]
        for i, clave in ((4, "n_con_criterio"), (5, "n_con_articulo")):
            if clave in rec["metricas"]:
                a[i] += f" ({rec['metricas'][clave]})"
    else:
        a = ["no disponible"] * len(REC)
    if dic["estado"] == "medido":
        m = dic["metricas"]
        b = [_f(m[k]) for k in DIC]
        b[3] += f" ({m['n_con_dictamen_emitido']})"
        b[4] += f" ({m['n_esperado_abstencion']})"
    else:
        b = ["no disponible"] * len(DIC)
    n_rec = str(rec["metricas"]["n_casos"]) if rec["estado"] == "medido" else "n/d"
    n_dic = str(dic["metricas"]["n_casos"]) if dic["estado"] == "medido" else "n/d"
    return "| " + " | ".join([r["config"], estado, n_rec, n_dic, *a, *b]) + " |"


def generar(paths: list[Path]) -> str:
    res = [json.loads(p.read_text("utf-8")) for p in paths]
    for r in res:
        if r.get("humo"):
            raise ValueError(f"{r.get('config')}: resultado de humo, no se tabula")
    res.sort(key=lambda r: ORDEN.index(r["config"]) if r["config"] in ORDEN else len(ORDEN))
    out = ["| " + " | ".join(CAB) + " |", "|" + "---|" * len(CAB)]
    out += [_fila(r) for r in res]
    return "\n".join(out) + "\n"


def elegir(directorio: Path, fecha: str | None, split: str = "todos") -> list[Path]:
    """Un resultado por configuración y split (el de fecha más reciente)."""
    por_config: dict[str, Path] = {}
    for p in sorted(directorio.glob(f"{fecha or '*'}_*.json")):
        r = json.loads(p.read_text("utf-8"))
        if r.get("entorno", {}).get("dataset", {}).get("split", "todos") == split:
            por_config[r["config"]] = p  # orden alfabético: gana la fecha más reciente
    return list(por_config.values())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=ROOT / "eval" / "results")
    ap.add_argument("--fecha")
    ap.add_argument("--split", default="todos", choices=["todos", "desarrollo", "ciego"])
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    paths = elegir(args.dir, args.fecha, args.split)
    if not paths:
        print("No hay resultados en", args.dir)
        return 1
    md = generar(paths)
    print(md)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
