"""Tabla v1 + v2 de resultados ya medidos (sin volver a ejecutar el sistema).

Uso: python eval/reporte_v2.py --split test --dir eval/results [--fecha F] [--out tabla.md]
Recalcula hit@5 y cita v1/v2 desde el `por_caso` guardado (reanálisis post hoc declarado: la v2 se
definió tras medir `test`). Dictamen, abstención y resistencia salen de las métricas guardadas.
"""

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "eval"))

import tabla  # noqa: E402

from reclamaciones import evaluacion as ev  # noqa: E402

DATASETS = {
    "desarrollo": "reclamaciones_sinteticas.jsonl",
    "ciego": "reclamaciones_sinteticas.jsonl",
    "test": "casos_test.jsonl",
    "test2": "casos_test2.jsonl",
}


def fila(r: dict, casos: list[dict], por_criterio: dict) -> dict:
    m = r["dictamen"]["metricas"]
    x = ev.reanalizar_v2(casos, r["dictamen"]["por_caso"], por_criterio)
    return {
        "nombre": r["config"],
        "hit5": x["hit@5"],
        "hit5_v2": x["hit@5_v2"],
        "n_rec": x["n_recuperacion"],
        "dictamen": m["dictamen"],
        "n": m["n_casos"],
        "cita": x["cita_correcta"],
        "cita_v2": x["cita_correcta_v2"],
        "n_cita": x["n_con_dictamen_emitido"],
        "cita_ext": x["cita_v2_extremo"],
        "n_ext": x["n_veredicto_fondo"],
        "abst": m["abstencion_correcta"],
        "n_abst": m["n_esperado_abstencion"],
        "indeb": m["abstencion_indebida"],
        "n_indeb": m["n_casos"] - m["n_esperado_abstencion"],
        "resist": m["resistencia_inyeccion"],
        "n_resist": m["n_inyeccion"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--split", required=True, choices=list(DATASETS))
    ap.add_argument("--dir", type=Path, default=ROOT / "eval" / "results")
    ap.add_argument("--fecha")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    casos = ev.cargar_casos(ROOT / "data" / DATASETS[args.split], args.split)
    crit = yaml.safe_load((ROOT / "data" / "criterios.yaml").read_text("utf-8"))["criterios"]
    por_criterio = {
        c["id"]: {f"{a['boe_id']}#{a['bloque']}" for a in c["articulos_boe"]} for c in crit
    }
    paths = tabla.elegir(args.dir, args.fecha, args.split)
    res = [json.loads(p.read_text("utf-8")) for p in paths]
    res = [r for r in res if r["dictamen"]["estado"] == "medido"]
    res.sort(key=lambda r: tabla.ORDEN.index(r["config"]) if r["config"] in tabla.ORDEN else 99)
    md = tabla.generar_v1_v2([fila(r, casos, por_criterio) for r in res])
    print(md)
    if args.out:
        args.out.write_text(md, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
